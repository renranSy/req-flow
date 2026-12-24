/**
 * Injects the ReqFlow runtime bridge into user-uploaded HTML prototypes.
 * Communication strictly uses window.postMessage between parent workbench and sandboxed iframe.
 */

const BRIDGE_RUNTIME_SCRIPT = String.raw`
<script data-reqflow-bridge="true">
(function () {
  if (window.__REQFLOW_BRIDGE_INSTALLED__) return;
  window.__REQFLOW_BRIDGE_INSTALLED__ = true;

  const post = (type, payload) => {
    try {
      window.parent.postMessage({ source: 'reqflow-bridge', type, payload }, '*');
    } catch (_) {}
  };

  // --- Shadow DOM overlay (isolated from prototype CSS) ---
  const host = document.createElement('div');
  host.id = '__reqflow_overlay_host__';
  host.style.cssText = 'position:fixed;inset:0;pointer-events:none;z-index:2147483647;';
  document.documentElement.appendChild(host);
  const shadow = host.attachShadow({ mode: 'open' });

  shadow.innerHTML = [
    '<style>',
    '  * { box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif; }',
    '  .rf-cursor {',
    '    position: fixed; left: 0; top: 0; width: 24px; height: 24px;',
    '    transform: translate(-120px, -120px); opacity: 0;',
    '    transition: transform 420ms cubic-bezier(0.22, 1, 0.36, 1), opacity 180ms ease;',
    '    pointer-events: none; z-index: 40;',
    '    filter: drop-shadow(0 2px 5px rgba(24,24,27,0.3));',
    '  }',
    '  .rf-cursor.visible { opacity: 1; }',
    '  .rf-cursor.pressing svg { transform: scale(0.86); }',
    '  .rf-cursor svg { transition: transform 110ms ease; display: block; }',
    '  .rf-ripple {',
    '    position: fixed; width: 30px; height: 30px; border-radius: 999px;',
    '    border: 2px solid #1d4ed8; background: rgba(29,78,216,0.14);',
    '    transform: translate(-50%,-50%) scale(0.25); opacity: 0;',
    '    pointer-events: none; z-index: 35;',
    '  }',
    '  .rf-ripple.pop { animation: rfPop 460ms ease-out forwards; }',
    '  @keyframes rfPop {',
    '    0% { transform: translate(-50%,-50%) scale(0.25); opacity: 0.95; }',
    '    100% { transform: translate(-50%,-50%) scale(1.75); opacity: 0; }',
    '  }',
    '  .rf-highlight {',
    '    position: fixed; border: 2px solid #1d4ed8; border-radius: 6px;',
    '    background: rgba(29,78,216,0.06); pointer-events: none; opacity: 0; z-index: 25;',
    '    transition: opacity 160ms ease, left 200ms ease, top 200ms ease, width 200ms ease, height 200ms ease;',
    '  }',
    '  .rf-highlight.visible { opacity: 1; }',
    '  .rf-picker-box {',
    '    position: fixed; border: 1.5px dashed #1d4ed8; border-radius: 4px;',
    '    background: rgba(29,78,216,0.07); pointer-events: none; display: none; z-index: 28;',
    '  }',
    '  .rf-picker-tag {',
    '    position: fixed; background: #18181b; color: #fafafa; font-size: 11px;',
    '    font-family: ui-monospace, monospace; padding: 2px 6px; border-radius: 4px;',
    '    pointer-events: none; display: none; z-index: 29; white-space: nowrap;',
    '  }',
    '  .rf-callout {',
    '    position: fixed; max-width: 320px; min-width: 210px;',
    '    background: #18181b; color: #fafafa; border: 1px solid #27272a;',
    '    border-radius: 8px; padding: 10px 13px;',
    '    box-shadow: 0 14px 32px rgba(0,0,0,0.24);',
    '    pointer-events: none; display: none; z-index: 38;',
    '    font-size: 12.5px; line-height: 1.5;',
    '    transition: left 220ms ease, top 220ms ease, opacity 180ms ease;',
    '  }',
    '  .rf-callout-head { display: flex; align-items: center; gap: 7px; font-weight: 600; color: #ffffff; }',
    '  .rf-callout-num {',
    '    font-family: ui-monospace, monospace; font-size: 11px; color: #93c5fd;',
    '    background: rgba(147,197,253,0.14); padding: 1px 5px; border-radius: 4px; flex-shrink: 0;',
    '  }',
    '  .rf-callout-body { margin-top: 5px; color: #d4d4d8; font-size: 12px; }',
    '</style>',
    '<div class="rf-highlight" id="rfHighlight"></div>',
    '<div class="rf-picker-box" id="rfPickerBox"></div>',
    '<div class="rf-picker-tag" id="rfPickerTag"></div>',
    '<div class="rf-ripple" id="rfRipple"></div>',
    '<div class="rf-callout" id="rfCallout">',
    '  <div class="rf-callout-head">',
    '    <span class="rf-callout-num" id="rfCalloutNum">01</span>',
    '    <span id="rfCalloutTitle"></span>',
    '  </div>',
    '  <div class="rf-callout-body" id="rfCalloutBody"></div>',
    '</div>',
    '<div class="rf-cursor" id="rfCursor">',
    '  <svg width="26" height="26" viewBox="0 0 24 24" fill="none">',
    '    <path d="M4.2 3.2L19.4 11.9L12.3 13.7L9.4 20.6L4.2 3.2Z" fill="#1d4ed8" stroke="#ffffff" stroke-width="1.8" stroke-linejoin="round"/>',
    '  </svg>',
    '</div>',
  ].join('\n');

  const cursorEl = shadow.getElementById('rfCursor');
  const rippleEl = shadow.getElementById('rfRipple');
  const highlightEl = shadow.getElementById('rfHighlight');
  const pickerBoxEl = shadow.getElementById('rfPickerBox');
  const pickerTagEl = shadow.getElementById('rfPickerTag');
  const calloutEl = shadow.getElementById('rfCallout');
  const calloutNumEl = shadow.getElementById('rfCalloutNum');
  const calloutTitleEl = shadow.getElementById('rfCalloutTitle');
  const calloutBodyEl = shadow.getElementById('rfCalloutBody');

  let recording = false;
  let picking = false;
  let showCallout = true;
  let lastCursorX = 48;
  let lastCursorY = 48;
  let activeHighlightRect = null;

  // --- Locator helpers ---
  function cssEscape(str) {
    if (window.CSS && typeof window.CSS.escape === 'function') return window.CSS.escape(str);
    return String(str).replace(/([ #;?%&,.+*~':"!^$[\]()=>|/@])/g, '\\$1');
  }

  function buildCssPath(el) {
    if (!el || el.nodeType !== 1) return '';
    const testId = el.getAttribute('data-testid');
    if (testId) return '[data-testid="' + cssEscape(testId) + '"]';
    if (el.id) return '#' + cssEscape(el.id);

    const parts = [];
    let cur = el;
    let depth = 0;
    while (cur && cur.nodeType === 1 && depth < 5) {
      let part = cur.tagName.toLowerCase();
      if (cur.id) {
        parts.unshift('#' + cssEscape(cur.id));
        break;
      }
      const nameAttr = cur.getAttribute('name');
      if (nameAttr) {
        part += '[name="' + cssEscape(nameAttr) + '"]';
        parts.unshift(part);
        break;
      }
      const parent = cur.parentElement;
      if (parent) {
        const siblings = Array.from(parent.children).filter((c) => c.tagName === cur.tagName);
        if (siblings.length > 1) {
          part += ':nth-of-type(' + (siblings.indexOf(cur) + 1) + ')';
        }
      }
      parts.unshift(part);
      cur = parent;
      depth++;
    }
    return parts.join(' > ');
  }

  function getLabelText(el) {
    if (!el) return '';
    if (el.id) {
      const lbl = document.querySelector('label[for="' + cssEscape(el.id) + '"]');
      if (lbl && lbl.textContent) return lbl.textContent.trim().slice(0, 40);
    }
    const aria = el.getAttribute('aria-label');
    if (aria) return aria.trim().slice(0, 40);
    const ph = el.getAttribute('placeholder');
    if (ph) return ph.trim().slice(0, 40);
    const txt = (el.innerText || el.textContent || '').replace(/\s+/g, ' ').trim();
    return txt.slice(0, 48);
  }

  function buildLocator(el) {
    const tag = el.tagName ? el.tagName.toLowerCase() : '';
    const text = (el.innerText || el.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 60);
    return {
      css: buildCssPath(el),
      text: tag === 'input' || tag === 'textarea' || tag === 'select' ? '' : text,
      tag,
      testId: el.getAttribute('data-testid') || '',
      ariaLabel: el.getAttribute('aria-label') || '',
      placeholder: el.getAttribute('placeholder') || '',
      name: el.getAttribute('name') || '',
    };
  }

  function isVisible(el) {
    if (!el || el.nodeType !== 1) return false;
    const style = window.getComputedStyle(el);
    if (style.display === 'none' || style.visibility === 'hidden' || Number(style.opacity) === 0) return false;
    const rect = el.getBoundingClientRect();
    return rect.width > 0 && rect.height > 0;
  }

  function resolveElement(locator) {
    if (!locator) return null;
    if (locator.testId) {
      const el = document.querySelector('[data-testid="' + cssEscape(locator.testId) + '"]');
      if (el) return el;
    }
    if (locator.css) {
      try {
        const el = document.querySelector(locator.css);
        if (el) return el;
      } catch (_) {}
    }
    if (locator.ariaLabel) {
      const el = document.querySelector('[aria-label="' + cssEscape(locator.ariaLabel) + '"]');
      if (el) return el;
    }
    if (locator.placeholder) {
      const el = document.querySelector('[placeholder="' + cssEscape(locator.placeholder) + '"]');
      if (el) return el;
    }
    if (locator.name) {
      const el = document.querySelector('[name="' + cssEscape(locator.name) + '"]');
      if (el) return el;
    }
    if (locator.text) {
      const targetText = locator.text.trim();
      const selector = locator.tag || 'button,a,[role="button"],label,div,span';
      const nodes = Array.from(document.querySelectorAll(selector));
      const exact = nodes.find((n) => (n.textContent || '').replace(/\s+/g, ' ').trim() === targetText);
      if (exact) return exact;
      const partial = nodes.find((n) => (n.textContent || '').replace(/\s+/g, ' ').trim().includes(targetText));
      if (partial) return partial;
    }
    return null;
  }

  function extractDomCatalog() {
    const selector = 'button, a, input, select, textarea, [role="button"], [data-testid], [onclick]';
    const nodes = Array.from(document.querySelectorAll(selector));
    const seen = new Set();
    const list = [];
    for (const el of nodes) {
      if (el.id === '__reqflow_overlay_host__') continue;
      const loc = buildLocator(el);
      const key = loc.testId || loc.css;
      if (!key || seen.has(key)) continue;
      seen.add(key);
      const options =
        el.tagName === 'SELECT'
          ? Array.from(el.options).map((o) => o.value || o.textContent || '').filter(Boolean)
          : [];
      list.push({
        tag: loc.tag,
        text: loc.text || getLabelText(el),
        css: loc.css,
        testId: loc.testId,
        ariaLabel: loc.ariaLabel,
        placeholder: loc.placeholder,
        name: loc.name,
        type: el.getAttribute('type') || '',
        options,
      });
      if (list.length >= 150) break;
    }
    return list;
  }

  // --- Visual overlay helpers ---
  function hideHighlight() {
    highlightEl.classList.remove('visible');
    activeHighlightRect = null;
  }

  function hideOverlays() {
    hideHighlight();
    calloutEl.style.display = 'none';
    cursorEl.classList.remove('visible');
  }

  function positionCallout(rect, stepIndex, step) {
    if (!showCallout || (!step.title && !step.narration)) {
      calloutEl.style.display = 'none';
      return;
    }
    calloutNumEl.textContent = String(stepIndex + 1).padStart(2, '0');
    calloutTitleEl.textContent = step.title || step.type;
    calloutBodyEl.textContent = step.narration || '';
    calloutBodyEl.style.display = step.narration ? 'block' : 'none';
    calloutEl.style.display = 'block';

    const box = calloutEl.getBoundingClientRect();
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    let top = rect.bottom + 12;
    if (top + box.height > vh - 14) {
      top = Math.max(12, rect.top - box.height - 12);
    }
    let left = rect.left;
    if (left + box.width > vw - 14) {
      left = Math.max(12, vw - box.width - 14);
    }
    left = Math.max(12, left);
    calloutEl.style.left = left + 'px';
    calloutEl.style.top = top + 'px';
  }

  function setNativeValue(el, value) {
    const tag = el.tagName;
    const proto =
      tag === 'TEXTAREA'
        ? window.HTMLTextAreaElement.prototype
        : tag === 'SELECT'
          ? window.HTMLSelectElement.prototype
          : window.HTMLInputElement.prototype;
    const descriptor = Object.getOwnPropertyDescriptor(proto, 'value');
    if (descriptor && descriptor.set) {
      descriptor.set.call(el, value);
    } else {
      el.value = value;
    }
    el.dispatchEvent(new Event('input', { bubbles: true }));
    el.dispatchEvent(new Event('change', { bubbles: true }));
  }

  function sleep(ms) {
    return new Promise((resolve) => setTimeout(resolve, ms));
  }

  async function executeStep(payload) {
    const { requestId, step, stepIndex, silent, speed } = payload;
    const rate = Math.max(0.5, Math.min(2.5, Number(speed) || 1));

    if (step.type === 'wait') {
      if (!silent) {
        await sleep(Math.round((step.delayMs || 800) / rate));
      }
      post('STEP_RESULT', { requestId, ok: true });
      return;
    }

    const el = resolveElement(step.locator);
    if (!el) {
      post('STEP_RESULT', {
        requestId,
        ok: false,
        error: '未在当前页面找到目标元素（' + (step.locator.testId || step.locator.css || step.locator.text || '未知定位') + '）',
      });
      return;
    }

    if (!silent) {
      el.scrollIntoView({ behavior: 'smooth', block: 'center', inline: 'nearest' });
      await sleep(Math.round(140 / rate));

      const rect = el.getBoundingClientRect();
      const targetX = rect.left + Math.min(rect.width * 0.52, Math.max(12, rect.width - 12));
      const targetY = rect.top + Math.min(rect.height * 0.52, Math.max(10, rect.height - 10));

      activeHighlightRect = rect;
      highlightEl.style.left = rect.left - 3 + 'px';
      highlightEl.style.top = rect.top - 3 + 'px';
      highlightEl.style.width = rect.width + 6 + 'px';
      highlightEl.style.height = rect.height + 6 + 'px';
      highlightEl.classList.add('visible');

      cursorEl.style.transitionDuration = Math.round(420 / rate) + 'ms';
      if (!cursorEl.classList.contains('visible')) {
        cursorEl.style.transform = 'translate(' + (lastCursorX - 4) + 'px, ' + (lastCursorY - 3) + 'px)';
        cursorEl.classList.add('visible');
        await sleep(30);
      }
      cursorEl.style.transform = 'translate(' + (targetX - 4) + 'px, ' + (targetY - 3) + 'px)';
      lastCursorX = targetX;
      lastCursorY = targetY;

      positionCallout(rect, stepIndex, step);
      await sleep(Math.round(380 / rate));

      // Fade out frame & highlight as the cursor arrives on the target element
      hideHighlight();
      await sleep(Math.round(40 / rate));

      if (step.type === 'click' || step.type === 'input' || step.type === 'select') {
        cursorEl.classList.add('pressing');
        rippleEl.style.left = targetX + 'px';
        rippleEl.style.top = targetY + 'px';
        rippleEl.classList.remove('pop');
        void rippleEl.offsetWidth;
        rippleEl.classList.add('pop');
        await sleep(Math.round(120 / rate));
        cursorEl.classList.remove('pressing');
      }
    }

    try {
      if (step.type === 'click') {
        el.focus && el.focus();
        el.click();
      } else if (step.type === 'input') {
        el.focus && el.focus();
        const val = String(step.value || '');
        if (silent || val.length <= 2) {
          setNativeValue(el, val);
        } else {
          // Crisp typewriter feel for visible playback
          setNativeValue(el, '');
          const chunkSize = val.length > 24 ? 3 : 1;
          const charDelay = Math.max(14, Math.min(42, Math.round(420 / Math.max(val.length, 1) / rate)));
          for (let i = chunkSize; i <= val.length + chunkSize - 1; i += chunkSize) {
            setNativeValue(el, val.slice(0, i));
            await sleep(charDelay);
          }
        }
      } else if (step.type === 'select') {
        el.focus && el.focus();
        const targetVal = String(step.value || '');
        if (el.tagName === 'SELECT') {
          const matchOpt = Array.from(el.options).find(
            (o) => o.value === targetVal || (o.textContent || '').trim() === targetVal
          );
          if (matchOpt) setNativeValue(el, matchOpt.value);
          else setNativeValue(el, targetVal);
        } else {
          setNativeValue(el, targetVal);
        }
      } else if (step.type === 'scroll') {
        el.scrollIntoView({ behavior: silent ? 'auto' : 'smooth', block: 'center' });
      }
      // highlight does not trigger mutation
    } catch (err) {
      post('STEP_RESULT', { requestId, ok: false, error: String(err) });
      return;
    }

    post('STEP_RESULT', { requestId, ok: true });
  }

  // --- Manual Recording ---
  const inputTimers = new WeakMap();

  document.addEventListener(
    'click',
    (e) => {
      const target = e.target;
      if (!(target instanceof Element)) return;

      if (picking) {
        e.preventDefault();
        e.stopPropagation();
        picking = false;
        pickerBoxEl.style.display = 'none';
        pickerTagEl.style.display = 'none';
        post('ELEMENT_PICKED', {
          locator: buildLocator(target),
          label: getLabelText(target),
        });
        return;
      }

      if (!recording) return;
      const interactive =
        target.closest('button, a, [role="button"], [data-testid], input[type="checkbox"], input[type="radio"], label') ||
        target;
      const tag = interactive.tagName.toLowerCase();
      if (tag === 'html' || tag === 'body') return;
      // Ignore simple focus click on text inputs/selects; those are captured by input/change
      if (tag === 'input' && !['checkbox', 'radio', 'submit', 'button'].includes(interactive.getAttribute('type') || '')) {
        return;
      }
      if (tag === 'textarea' || tag === 'select') return;

      const locator = buildLocator(interactive);
      const label = getLabelText(interactive) || locator.testId || tag;
      post('RECORDED_ACTION', {
        type: 'click',
        title: '点击「' + label + '」',
        narration: '',
        locator,
        value: '',
        delayMs: 900,
      });
    },
    true
  );

  document.addEventListener(
    'input',
    (e) => {
      if (!recording) return;
      const target = e.target;
      if (!(target instanceof HTMLInputElement || target instanceof HTMLTextAreaElement)) return;
      if (['checkbox', 'radio', 'button', 'submit'].includes(target.type)) return;

      const prevTimer = inputTimers.get(target);
      if (prevTimer) clearTimeout(prevTimer);
      const timer = setTimeout(() => {
        const locator = buildLocator(target);
        const label = getLabelText(target) || locator.name || '输入框';
        post('RECORDED_ACTION', {
          type: 'input',
          title: '在「' + label + '」中输入内容',
          narration: '',
          locator,
          value: target.value,
          delayMs: 950,
        });
      }, 550);
      inputTimers.set(target, timer);
    },
    true
  );

  document.addEventListener(
    'change',
    (e) => {
      if (!recording) return;
      const target = e.target;
      if (!(target instanceof HTMLSelectElement)) return;
      const locator = buildLocator(target);
      const label = getLabelText(target) || '下拉框';
      const selectedText = target.options[target.selectedIndex]?.textContent?.trim() || target.value;
      post('RECORDED_ACTION', {
        type: 'select',
        title: '选择「' + label + '」为 ' + selectedText,
        narration: '',
        locator,
        value: target.value,
        delayMs: 850,
      });
    },
    true
  );

  document.addEventListener(
    'mousemove',
    (e) => {
      if (activeHighlightRect && highlightEl.classList.contains('visible')) {
        const r = activeHighlightRect;
        if (e.clientX >= r.left - 4 && e.clientX <= r.right + 4 && e.clientY >= r.top - 4 && e.clientY <= r.bottom + 4) {
          hideHighlight();
        }
      }
      if (!picking) return;
      const target = e.target;
      if (!(target instanceof Element)) return;
      const rect = target.getBoundingClientRect();
      pickerBoxEl.style.display = 'block';
      pickerBoxEl.style.left = rect.left + 'px';
      pickerBoxEl.style.top = rect.top + 'px';
      pickerBoxEl.style.width = rect.width + 'px';
      pickerBoxEl.style.height = rect.height + 'px';

      const tagDesc = target.getAttribute('data-testid')
        ? '[data-testid="' + target.getAttribute('data-testid') + '"]'
        : target.id
          ? '#' + target.id
          : target.tagName.toLowerCase();
      pickerTagEl.textContent = tagDesc;
      pickerTagEl.style.display = 'block';
      pickerTagEl.style.left = Math.max(6, rect.left) + 'px';
      pickerTagEl.style.top = Math.max(6, rect.top - 24) + 'px';
    },
    true
  );

  // --- Message Handler from Parent ---
  window.addEventListener('message', (event) => {
    const msg = event.data;
    if (!msg || msg.source !== 'reqflow-host') return;
    switch (msg.type) {
      case 'SET_RECORDING':
        recording = Boolean(msg.payload?.enabled);
        if (recording) hideOverlays();
        break;
      case 'SET_PICKING':
        picking = Boolean(msg.payload?.enabled);
        if (!picking) {
          pickerBoxEl.style.display = 'none';
          pickerTagEl.style.display = 'none';
        }
        break;
      case 'SET_SHOW_CALLOUT':
        showCallout = Boolean(msg.payload?.enabled);
        if (!showCallout) calloutEl.style.display = 'none';
        break;
      case 'HIDE_OVERLAYS':
        hideOverlays();
        break;
      case 'EXTRACT_DOM':
        post('DOM_CATALOG', extractDomCatalog());
        break;
      case 'EXEC_STEP':
        executeStep(msg.payload);
        break;
    }
  });

  // Notify parent when DOM is ready
  const notifyReady = () => {
    post('READY', { domElements: extractDomCatalog() });
  };
  if (document.readyState === 'complete' || document.readyState === 'interactive') {
    setTimeout(notifyReady, 20);
  } else {
    document.addEventListener('DOMContentLoaded', () => setTimeout(notifyReady, 20));
  }
})();
</script>
`;

export function injectBridgeIntoHtml(rawHtml: string): string {
  const html = rawHtml?.trim()
    ? rawHtml
    : `<!DOCTYPE html><html lang="zh-CN"><head><meta charset="UTF-8"><style>body{font-family:-apple-system,sans-serif;display:flex;align-items:center;justify-content:center;height:100vh;margin:0;background:#fafaf8;color:#71717a;font-size:14px;}</style></head><body>请在左侧上传 HTML 原型文件</body></html>`

  if (html.includes('</body>')) {
    return html.replace('</body>', `${BRIDGE_RUNTIME_SCRIPT}\n</body>`)
  }
  return `${html}\n${BRIDGE_RUNTIME_SCRIPT}`
}
