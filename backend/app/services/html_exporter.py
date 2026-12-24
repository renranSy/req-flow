from __future__ import annotations

import json
from app.models import Project


STANDALONE_PLAYER_SCRIPT = r"""
<script data-reqflow-standalone="true">
(function() {
  const FLOWS = __REQFLOW_FLOWS_JSON__;
  if (!Array.isArray(FLOWS) || FLOWS.length === 0) return;

  const host = document.createElement('div');
  host.id = 'reqflow-standalone-host';
  host.style.cssText = 'position:fixed;inset:0;pointer-events:none;z-index:2147483647;';
  document.documentElement.appendChild(host);
  const shadow = host.attachShadow({ mode: 'open' });

  shadow.innerHTML = `
    <style>
      * { box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", sans-serif; }
      .cursor {
        position: fixed; left: 0; top: 0; width: 22px; height: 22px;
        transform: translate(-100px, -100px);
        transition: transform 420ms cubic-bezier(0.22, 1, 0.36, 1);
        pointer-events: none; z-index: 30;
        filter: drop-shadow(0 2px 6px rgba(0,0,0,0.28));
      }
      .ripple {
        position: fixed; width: 28px; height: 28px; border-radius: 999px;
        border: 2px solid #2563eb; background: rgba(37,99,235,0.16);
        transform: translate(-50%,-50%) scale(0.3); opacity: 0; pointer-events: none; z-index: 25;
      }
      .ripple.pop { animation: rf-pop 480ms ease-out forwards; }
      @keyframes rf-pop {
        0% { transform: translate(-50%,-50%) scale(0.3); opacity: 0.9; }
        100% { transform: translate(-50%,-50%) scale(1.7); opacity: 0; }
      }
      .ring {
        position: fixed; border: 2px solid #1d4ed8; border-radius: 6px;
        background: rgba(29,78,216,0.06); pointer-events: none;
        transition: opacity 160ms ease, left 200ms ease, top 200ms ease, width 200ms ease, height 200ms ease;
        opacity: 0; z-index: 20;
      }
      .ring.visible { opacity: 1; }
      .callout {
        position: fixed; max-width: 320px; background: #18181b; color: #fafafa;
        padding: 10px 14px; border-radius: 8px; box-shadow: 0 12px 30px rgba(0,0,0,0.22);
        pointer-events: none; display: none; z-index: 28; font-size: 12.5px; line-height: 1.5;
      }
      .callout-head { font-weight: 600; margin-bottom: 3px; display: flex; gap: 6px; align-items: center; }
      .callout-idx { font-family: ui-monospace, monospace; font-size: 11px; color: #93c5fd; }
      .callout-body { color: #d4d4d8; }
      .dock {
        position: fixed; bottom: 16px; left: 50%; transform: translateX(-50%);
        pointer-events: auto; display: flex; align-items: center; gap: 8px;
        background: rgba(255,255,255,0.96); border: 1px solid #d4d4ce;
        border-radius: 10px; padding: 8px 12px;
        box-shadow: 0 10px 28px rgba(0,0,0,0.12); color: #18181b; font-size: 12.5px;
      }
      select, button {
        height: 30px; border-radius: 6px; border: 1px solid #d4d4ce;
        background: #fff; color: #18181b; padding: 0 10px; font-size: 12.5px; cursor: pointer;
      }
      button:hover { background: #f4f4f0; }
      button.primary { background: #18181b; color: #fff; border-color: #18181b; }
      .step-label { font-family: ui-monospace, monospace; color: #52525b; padding: 0 4px; }
    </style>
    <div class="ring" id="rfRing"></div>
    <div class="ripple" id="rfRipple"></div>
    <div class="callout" id="rfCallout">
      <div class="callout-head"><span class="callout-idx" id="rfIdx"></span><span id="rfTitle"></span></div>
      <div class="callout-body" id="rfNote"></div>
    </div>
    <svg class="cursor" id="rfCursor" viewBox="0 0 24 24" fill="none">
      <path d="M4.2 3.2L19.4 11.9L12.3 13.7L9.4 20.6L4.2 3.2Z" fill="#1d4ed8" stroke="#ffffff" stroke-width="1.8" stroke-linejoin="round"/>
    </svg>
    <div class="dock">
      <select id="rfFlowSelect"></select>
      <button id="rfPrev">上一步</button>
      <button class="primary" id="rfPlay">播放</button>
      <button id="rfNext">下一步</button>
      <span class="step-label" id="rfStepLabel">0 / 0</span>
    </div>
  `;

  const cursor = shadow.getElementById('rfCursor');
  const ring = shadow.getElementById('rfRing');
  const ripple = shadow.getElementById('rfRipple');
  const callout = shadow.getElementById('rfCallout');
  const rfIdx = shadow.getElementById('rfIdx');
  const rfTitle = shadow.getElementById('rfTitle');
  const rfNote = shadow.getElementById('rfNote');
  const select = shadow.getElementById('rfFlowSelect');
  const stepLabel = shadow.getElementById('rfStepLabel');
  const playBtn = shadow.getElementById('rfPlay');

  FLOWS.forEach((f, i) => {
    const opt = document.createElement('option');
    opt.value = String(i);
    opt.textContent = f.name;
    select.appendChild(opt);
  });

  let flowIdx = 0;
  let stepIdx = -1;
  let playing = false;
  let timer = null;

  function findEl(loc) {
    if (!loc) return null;
    if (loc.testId) {
      const el = document.querySelector(`[data-testid="${CSS.escape(loc.testId)}"]`);
      if (el) return el;
    }
    if (loc.css) {
      try {
        const el = document.querySelector(loc.css);
        if (el) return el;
      } catch {}
    }
    if (loc.text) {
      const nodes = Array.from(document.querySelectorAll(loc.tag || 'button,a,label,div,span'));
      const found = nodes.find(n => (n.textContent || '').trim() === loc.text.trim());
      if (found) return found;
    }
    return null;
  }

  function setInputValue(el, val) {
    const proto = el.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
    const setter = Object.getOwnPropertyDescriptor(proto, 'value')?.set;
    if (setter) setter.call(el, val); else el.value = val;
    el.dispatchEvent(new Event('input', { bubbles: true }));
    el.dispatchEvent(new Event('change', { bubbles: true }));
  }

  function updateLabel() {
    const steps = FLOWS[flowIdx].steps || [];
    stepLabel.textContent = `${Math.max(0, stepIdx + 1)} / ${steps.length}`;
    playBtn.textContent = playing ? '暂停' : '播放';
  }

  async function runStep(index) {
    const steps = FLOWS[flowIdx].steps || [];
    if (index < 0 || index >= steps.length) { playing = false; updateLabel(); return; }
    stepIdx = index;
    updateLabel();
    const step = steps[index];
    const el = findEl(step.locator);
    if (el) {
      el.scrollIntoView({ behavior: 'smooth', block: 'center' });
      const rect = el.getBoundingClientRect();
      const cx = rect.left + rect.width / 2;
      const cy = rect.top + rect.height / 2;
      ring.style.left = (rect.left - 3) + 'px';
      ring.style.top = (rect.top - 3) + 'px';
      ring.style.width = (rect.width + 6) + 'px';
      ring.style.height = (rect.height + 6) + 'px';
      ring.classList.add('visible');
      cursor.style.transform = `translate(${cx - 4}px, ${cy - 3}px)`;

      rfIdx.textContent = String(index + 1).padStart(2, '0');
      rfTitle.textContent = step.title || step.type;
      rfNote.textContent = step.narration || '';
      callout.style.display = 'block';
      const topPos = rect.bottom + 12 + 80 > window.innerHeight ? Math.max(12, rect.top - 84) : rect.bottom + 12;
      callout.style.left = Math.min(window.innerWidth - 336, Math.max(12, rect.left)) + 'px';
      callout.style.top = topPos + 'px';

      await new Promise(r => setTimeout(r, 390));
      ring.classList.remove('visible');
      await new Promise(r => setTimeout(r, 40));
      ripple.style.left = cx + 'px';
      ripple.style.top = cy + 'px';
      ripple.classList.remove('pop');
      void ripple.offsetWidth;
      ripple.classList.add('pop');

      if (step.type === 'click') el.click();
      else if (step.type === 'input') { el.focus(); setInputValue(el, step.value || ''); }
      else if (step.type === 'select') { el.value = step.value || ''; el.dispatchEvent(new Event('change', { bubbles: true })); }
    }
    if (playing) {
      timer = setTimeout(() => {
        if (stepIdx + 1 < steps.length) runStep(stepIdx + 1);
        else { playing = false; updateLabel(); }
      }, step.delayMs || 950);
    }
  }

  playBtn.onclick = () => {
    if (playing) { playing = false; clearTimeout(timer); updateLabel(); }
    else {
      playing = true;
      const steps = FLOWS[flowIdx].steps || [];
      const next = stepIdx + 1 >= steps.length ? 0 : stepIdx + 1;
      runStep(next);
    }
  };
  shadow.getElementById('rfNext').onclick = () => { playing = false; clearTimeout(timer); runStep(stepIdx + 1); };
  shadow.getElementById('rfPrev').onclick = () => { playing = false; clearTimeout(timer); location.reload(); };
  select.onchange = () => { playing = false; clearTimeout(timer); flowIdx = Number(select.value); stepIdx = -1; updateLabel(); };
  updateLabel();
})();
</script>
"""


def build_standalone_html(project: Project) -> str:
    flows_json = json.dumps([f.model_dump() for f in project.flows], ensure_ascii=False)
    # Prevent closing script tag injection
    flows_json = flows_json.replace("</", "<\\/")
    script = STANDALONE_PLAYER_SCRIPT.replace("__REQFLOW_FLOWS_JSON__", flows_json)
    html = project.prototypeHtml or "<!DOCTYPE html><html><body></body></html>"
    if "</body>" in html:
        return html.replace("</body>", f"{script}\n</body>", 1)
    return html + "\n" + script
