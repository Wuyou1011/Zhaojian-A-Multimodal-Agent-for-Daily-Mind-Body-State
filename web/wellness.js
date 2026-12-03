/* 照见 · 心理调节工具（需求3）
 * 首页最前面的心理健康自助模块：按情绪分类选择预设调节方法，支持自定义。
 */
const wellnessCss = `
/* 心理调节卡 — 首页最前面的主模块 */
.wellness-hero {
  position: relative;
  margin-bottom: 18px;
  border: 1px solid #cbdcd3;
  border-radius: 22px;
  background: linear-gradient(140deg, #edf7f0, #f5faf3 55%, #eff7ec);
  box-shadow: 0 9px 34px -20px #344f536b, inset 0 1px #fffffff5;
  overflow: hidden;
}
.wellness-hero-inner {
  padding: clamp(22px, 3.5vw, 36px);
}
.wellness-hero h2 {
  margin: 0 0 6px;
  font: 700 clamp(1.35rem, 2vw, 1.8rem)/1.3 var(--lake-display);
  color: var(--lake-ink);
}
.wellness-hero .wellness-sub {
  margin: 0 0 16px;
  font-size: .92rem;
  color: #48665b;
}

/* 情绪分类标签 */
.wellness-cats {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 18px;
}
.wellness-cats button {
  border: 1px solid #b7d1c0;
  background: #f6fbf7;
  color: #305b4b;
  border-radius: 12px;
  padding: 8px 15px;
  font-size: .88rem;
  font-weight: 600;
  cursor: pointer;
  transition: background .15s, border-color .15s;
}
.wellness-cats button:hover { background: #e4f1e7; }
.wellness-cats .wcat-selected {
  background: #d3e8db;
  border-color: #548b72;
  color: #1b4639;
  box-shadow: inset 0 0 0 1px #7ca290;
}

/* 单一方法的卡片 */
.wellness-method {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  align-items: center;
  gap: 14px;
  padding: 14px 16px;
  margin-bottom: 9px;
  border: 1px solid #cfe2d5;
  border-radius: 16px;
  background: linear-gradient(135deg, #ffffff, #f3f9f3);
  transition: border-color .15s, box-shadow .15s;
}
.wellness-method:hover {
  border-color: #9cbfaa;
  box-shadow: 0 3px 14px #2b57462a;
}
.wellness-method .wm-emoji {
  font-size: 1.8rem;
  line-height: 1;
  width: 44px;
  text-align: center;
}
.wellness-method .wm-body h3 {
  margin: 0 0 4px;
  font: 700 1.05rem/1.4 var(--lake-display);
  color: var(--lake-ink);
}
.wellness-method .wm-body p {
  margin: 0;
  font-size: .85rem;
  color: #4e6c61;
  line-height: 1.6;
}
.wellness-method .wm-body .wm-theory {
  display: block;
  margin-top: 6px;
  font-size: .76rem;
  color: #6e8a7c;
  font-style: italic;
}
.wellness-method .wm-start {
  flex-shrink: 0;
  white-space: nowrap;
}

/* 自定义方法区 */
.wellness-custom {
  margin-top: 18px;
  padding-top: 16px;
  border-top: 1px dashed #bdd6c6;
}
.wellness-custom summary {
  font-weight: 650;
  color: #2f5849;
  cursor: pointer;
  padding: 4px 0;
}
.wellness-custom-form {
  display: grid;
  gap: 10px;
  margin-top: 12px;
  padding: 14px;
  border: 1px solid #d9e7dc;
  border-radius: 14px;
  background: #f8fdf8;
}
.wellness-custom-form label {
  display: grid;
  gap: 4px;
  font-weight: 600;
  font-size: .86rem;
  color: #38574c;
}
.wellness-custom-form input, .wellness-custom-form textarea {
  padding: 8px 10px;
  border: 1px solid #c7d8cc;
  border-radius: 8px;
  font: inherit;
}
.wellness-custom-form textarea { min-height: 64px; resize: vertical; }
.wellness-custom-form .wm-form-row {
  display: flex;
  gap: 10px;
  align-items: end;
  flex-wrap: wrap;
}
.wellness-my-list {
  margin-top: 12px;
  display: grid;
  gap: 8px;
}

@media (max-width: 760px) {
  .wellness-hero-inner { padding: 18px 14px; }
  .wellness-method { gap: 10px; padding: 12px; }
  .wellness-method .wm-emoji { font-size: 1.5rem; width: 36px; }
}`;

let wPresets = [];
let wCustom = [];
let wLoaded = false;
let wCategory = '压力大';

export async function loadWellness(api) {
  if (!wLoaded) {
    try {
      const [presets, custom] = await Promise.all([
        api('/api/wellness/presets'),
        api('/api/wellness/custom'),
      ]);
      wPresets = presets;
      wCustom = custom || [];
    } catch {
      wPresets = [];
      wCustom = [];
    }
    wLoaded = true;
  }
  return { presets: wPresets, custom: wCustom };
}

export function renderWellnessBlock(ctx) {
  if (!document.getElementById('wellness-style')) {
    const style = document.createElement('style');
    style.id = 'wellness-style';
    style.textContent = wellnessCss;
    document.head.append(style);
  }

  const { api, escape: esc } = ctx;
  const currentCat = wPresets.find(c => c.category === wCategory) || wPresets[0] || null;

  const catButtons = (wPresets.length ? wPresets : []).map(cat =>
    `<button class="${cat.category === wCategory ? 'wcat-selected' : ''}" data-wcat="${esc(cat.category)}">${esc(cat.emoji)} ${esc(cat.category)}</button>`
  ).join('');

  const methods = currentCat ? currentCat.methods.map(m => {
    return `<section class="wellness-method">
      <span class="wm-emoji" aria-hidden="true">${esc(m.emoji)}</span>
      <div class="wm-body">
        <h3>${esc(m.title)}</h3>
        <p>${esc(m.description)}</p>
        <span class="wm-theory">💡 ${esc(m.theory)}</span>
      </div>
      <button class="wm-start primary" data-wmethod="${m.id}" data-wcategory="${esc(currentCat.category)}">开始 ${m.seconds / 60} 分钟 →</button>
    </section>`;
  }).join('') : '<p>暂时没有推荐的方法。</p>';

  const customList = wCustom.map(m => {
    return `<section class="wellness-method">
      <span class="wm-emoji" aria-hidden="true">✨</span>
      <div class="wm-body">
        <h3>${esc(m.title)}</h3>
        <p>${esc(m.description)}</p>
      </div>
      <button class="wm-start" data-wmethod="custom_${m.id}" data-wcategory="${esc(m.category)}">开始 ${m.seconds / 60} 分钟 →</button>
    </section>`;
  }).join('');

  return `<section class="wellness-hero card" aria-labelledby="wellness-heading">
    <div class="wellness-hero-inner">
      <h2 id="wellness-heading">现在感觉怎么样？</h2>
      <p class="wellness-sub">选一个最接近你此刻感受的分类，照着做就好。</p>
      <div class="wellness-cats" role="tablist">${catButtons}</div>
      <div class="wellness-methods">${methods}</div>
      <details class="wellness-custom">
        <summary>＋ 添加我自己的放松方法</summary>
        <form class="wellness-custom-form" data-wform="custom">
          <label>分类<select name="wcat"><option value="其他">其他</option>${(wPresets.length ? wPresets : []).map(cat => `<option value="${esc(cat.category)}">${esc(cat.category)}</option>`).join('')}</select></label>
          <label>方法名称<input name="wtitle" maxlength="60" placeholder="例如：看一集喜欢的老剧" required></label>
          <label>简单说明<textarea name="wdesc" maxlength="200" placeholder="写下具体的步骤，比如：打开视频网站，找到收藏夹，点播放。" required></textarea></label>
          <label>预计时长（秒）<input name="wseconds" type="number" value="120" min="30" max="900"></label>
          <div class="wm-form-row"><button class="primary" type="submit">保存到我的方法库</button></div>
        </form>
      </details>
      ${customList ? `<div class="wellness-my-list">${customList}</div>` : ''}
    </div>
  </section>`;
}