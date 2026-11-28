#!/usr/bin/env python3
"""Verify submitted WebGL2 text transforms and glyph pixels in private Chromium.

Uses its DevTools pipe and reads only the fixture's private framebuffer.
"""

import json
import os
import re
from pathlib import Path
import select
import shutil
import subprocess
import sys
import time

html, profile = sys.argv[1], Path(sys.argv[2])
backend = sys.argv[3]
shutil.rmtree(profile, ignore_errors=True)
profile.mkdir(parents=True)
environment = dict(os.environ)
for name in ("DISPLAY", "WAYLAND_DISPLAY", "XAUTHORITY", "GDK_DISPLAY", "DBUS_SESSION_BUS_ADDRESS",
             "SESSION_MANAGER"):
    environment.pop(name, None)
environment["YUE_DESKTOP_RECOVERY"] = "0"
browser = subprocess.Popen(
    ["sh", "-c", 'exec 3<&0 4>&1 "$@" </dev/null >/dev/null', "chromium",
     os.environ.get("CHROMIUM", "chromium"), "--headless", "--no-sandbox", "--enable-unsafe-swiftshader",
     "--enable-webgl", "--use-gl=angle", "--use-angle=swiftshader",
     "--disable-dev-shm-usage", "--no-first-run", "--no-default-browser-check",
     "--remote-debugging-pipe", "--user-data-dir=" + str(profile), "about:blank"],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=(profile / "chromium.log").open("wb"), env=environment)
diagnostics = []
received = b""
sequence = 0
session = None


def command(method, **params):
    global received, sequence
    sequence += 1
    message = {"id": sequence, "method": method, "params": params}
    if session:
        message["sessionId"] = session
    browser.stdin.write(json.dumps(message).encode() + b"\0")
    browser.stdin.flush()
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        while b"\0" in received:
            raw, received = received.split(b"\0", 1)
            if not raw:
                continue
            reply = json.loads(raw)
            if reply.get('method')=='Runtime.consoleAPICalled' and reply['params'].get('type')=='error':
                diagnostics.append([arg.get('value',arg.get('description','')) for arg in reply['params']['args']])
            if reply.get("method") == "Runtime.exceptionThrown":
                detail = reply["params"].get("exceptionDetails", {})
                diagnostics.append((detail.get("exception") or {}).get("description") or detail.get("text"))
            if reply.get("id") == sequence:
                if "error" in reply:
                    raise RuntimeError(method + ": " + json.dumps(reply["error"]))
                return reply.get("result", {})
        if select.select([browser.stdout], [], [], 0.5)[0]:
            data = os.read(browser.stdout.fileno(), 1 << 20)
            if not data:
                raise RuntimeError("Private Chromium exited with code " + str(browser.poll()) + "; see " + str(profile / "chromium.log"))
            received += data
    raise TimeoutError(method)


def evaluate(expression):
    result = command("Runtime.evaluate", expression=expression, returnByValue=True)
    if "exceptionDetails" in result:
        raise RuntimeError(json.dumps(result["exceptionDetails"])[:2000])
    return result.get("result", {}).get("value")


try:
    target = next(item["targetId"] for item in command("Target.getTargets")["targetInfos"] if item["type"] == "page")
    session = command("Target.attachToTarget", targetId=target, flatten=True)["sessionId"]
    command("Runtime.enable")
    command("Page.enable")
    command("Emulation.setDeviceMetricsOverride", width=640, height=480, deviceScaleFactor=1, mobile=False)
    command("Page.addScriptToEvaluateOnNewDocument", source=r"""
      globalThis.__rotatedCalls=[];
      const glyphTextures=new WeakMap();
      let pendingGlyph=null;
      for (const Type of [globalThis.CanvasRenderingContext2D,globalThis.OffscreenCanvasRenderingContext2D]) {
        if (!Type) continue;
        const draw=Type.prototype.fillText;
        Type.prototype.fillText=function(text,...args) {
          if (text==='Rotated' || text==='Horizontal') pendingGlyph={text,font:this.font};
          return draw.call(this,text,...args);
        };
      }
      const Type=globalThis.WebGL2RenderingContext;
      if (Type) {
        const upload=Type.prototype.texImage2D;
        Type.prototype.texImage2D=function(...args) {
          const result=upload.apply(this,args);
          if (pendingGlyph) {
            const texture=this.getParameter(this.TEXTURE_BINDING_2D);
            if (texture) glyphTextures.set(texture,pendingGlyph);
            pendingGlyph=null;
          }
          return result;
        };
        const draw=Type.prototype.drawElements;
        Type.prototype.drawElements=function(mode,count,type,offset) {
          const glyph=glyphTextures.get(this.getParameter(this.TEXTURE_BINDING_2D));
          const observe=glyph && !__rotatedCalls.some(call=>call.text===glyph.text);
          const viewport=observe ? this.getParameter(this.VIEWPORT) : null;
          function pixels(gl) {
            const data=new Uint8Array(viewport[2]*viewport[3]*4);
            gl.readPixels(viewport[0],viewport[1],viewport[2],viewport[3],gl.RGBA,gl.UNSIGNED_BYTE,data);
            return data;
          }
          const before=observe ? pixels(this) : null;
          const result=draw.call(this,mode,count,type,offset);
          if (observe) {
            const after=pixels(this);
            let changedPixels=0;
            for (let at=0;at<after.length;at+=4) {
              if (after[at]!==before[at] || after[at+1]!==before[at+1] ||
                  after[at+2]!==before[at+2] || after[at+3]!==before[at+3]) changedPixels++;
            }
            // Read the actual submitted indices and the shader's bound attributes;
            // the atlas fillText transform is unrelated to the final UI transform.
            const indices=type===this.UNSIGNED_SHORT ? new Uint16Array(count) : new Uint32Array(count);
            this.getBufferSubData(this.ELEMENT_ARRAY_BUFFER,offset,indices);
            const program=this.getParameter(this.CURRENT_PROGRAM);
            const previous=this.getParameter(this.ARRAY_BUFFER_BINDING);
            const attribute=(name,size,vertex)=>{
              const location=this.getAttribLocation(program,name);
              const buffer=this.getVertexAttrib(location,this.VERTEX_ATTRIB_ARRAY_BUFFER_BINDING);
              const stride=this.getVertexAttrib(location,this.VERTEX_ATTRIB_ARRAY_STRIDE);
              const start=this.getVertexAttribOffset(location,this.VERTEX_ATTRIB_ARRAY_POINTER);
              const values=new Float32Array(size);
              this.bindBuffer(this.ARRAY_BUFFER,buffer);
              this.getBufferSubData(this.ARRAY_BUFFER,start+vertex*stride,values);
              return Array.from(values);
            };
            const vertices=[];
            try {
              for (const vertex of new Set(indices)) {
                const matrix=attribute('aMatrix',4,vertex);
                const origin=attribute('aOrigin',2,vertex);
                vertices.push([...matrix,...origin]);
              }
            } finally { this.bindBuffer(this.ARRAY_BUFFER,previous); }
            const [a,b,c,d,e,f]=vertices[0];
            __rotatedCalls.push({...glyph,a,b,c,d,e,f,vertices,changedPixels});
          }
          return result;
        };
      }
    """)
    command("Page.navigate",url=html)
    command('Page.bringToFront')
    deadline=time.monotonic()+30
    while time.monotonic()<deadline:
        value=evaluate("({calls:globalThis.__rotatedCalls||[]})")
        if all(any(c['text']==label for c in value['calls']) for label in ('Rotated','Horizontal')):
            break
        time.sleep(.05)
    assert not diagnostics,diagnostics
    assert value['calls'],(value,evaluate('({body:document.body.innerText.slice(0,1200),frames:globalThis.__fixtureFrames,paint:globalThis.__fixturePaint,visibility:document.visibilityState,ready:document.readyState,module:typeof Module,called:typeof Module!=="undefined"?Module.calledRun:null,main:typeof Module!=="undefined"?typeof Module._main:null,canvases:[...document.querySelectorAll("canvas")].map(n=>[n.width,n.height])})'))
    import math
    rotated=next(c for c in value['calls'] if c['text']=='Rotated')
    flat=next(c for c in value['calls'] if c['text']=='Horizontal')
    assert rotated['font']==flat['font'] and float(re.search(r'([0-9.]+)px',rotated['font']).group(1))>=24,(rotated,flat)
    c=math.cos(math.radians(27.5));s=math.sin(math.radians(27.5))
    for actual,expected in [(rotated['a'],c),(rotated['b'],s),(rotated['c'],-s),(rotated['d'],c),
                            (rotated['e'],190-c*190+s*120),(rotated['f'],120-s*190-c*120),
                            (flat['a'],1),(flat['b'],0),(flat['c'],0),(flat['d'],1)]:
        assert abs(actual-expected)<.02,(rotated,flat,actual,expected)
    assert rotated['changedPixels']>100 and flat['changedPixels']>100,(rotated,flat)
    for call in (rotated,flat):
        assert all(abs(value-call[key])<.02 for vertex in call['vertices']
                   for value,key in zip(vertex,('a','b','c','d','e','f'))),call
    assert not diagnostics,diagnostics
    print(backend+': real renderer arbitrary angle, centre pivot, full font size and transform restoration PASS')
    print('GPU glyph draw changed pixels: Rotated='+str(rotated['changedPixels'])+
          ', Horizontal='+str(flat['changedPixels']))
finally:
    try:
        command('Browser.close')
    except Exception:
        pass
    try:
        browser.wait(timeout=10)
    except subprocess.TimeoutExpired:
        browser.terminate();browser.wait(timeout=10)
