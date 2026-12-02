const BG_KEY = 'zhaojian.bg';
const BG_THEMES = [
  {key:'',   label:'湖光 · 默认', desc:'清透的淡绿湖光，与应用原有配色一致。'},
  {key:'ice',   label:'蓝白 · 简约', desc:'清淡的蓝白渐变，清爽、安静。'},
  {key:'dusk',  label:'黄昏 · 温暖', desc:'暖橙色黄昏渐变，柔和舒适。'},
  {key:'lilac', label:'粉紫 · 柔和', desc:'粉紫渐变，轻柔放松。'},
];

export function applyBg(value) {
  const selected = BG_THEMES.map(t => t.key).includes(value) ? value : '';
  try {
    if (selected) { localStorage.setItem(BG_KEY, selected); document.body.setAttribute('data-bg', selected); }
    else          { localStorage.removeItem(BG_KEY); document.body.removeAttribute('data-bg'); }
  } catch {/* 存储不可用时仍允许临时切换 */}
  return selected;
}

export async function renderProfile(root, ctx) {
  if (!document.querySelector('link[data-profile-style]')) {
    const link = document.createElement('link');
    link.rel = 'stylesheet';
    link.href = '/profile.css';
    link.dataset.profileStyle = '';
    document.head.append(link);
  }
  const {user, api, escape: esc} = ctx;
  const profile = await api('/api/profile');
  const known = ['female', 'male'].includes(user.gender);
  const options = [['female', '女生'], ['male', '男生']];
  const currentBg = (() => { try { return localStorage.getItem(BG_KEY) || ''; } catch { return ''; } })();
  root.innerHTML = `<div class="profile-page">
    <section class="card"><h1>个人资料</h1><p>${esc(user.name)} · ${esc(user.username)}</p>
    <form><fieldset class="profile-options"><legend>性别</legend>
    ${options.map(([value,label])=>`<label><input type="radio" name="gender" value="${value}" ${user.gender===value?'checked':''} required> ${label}</label>`).join('')}</fieldset>
    <p class="muted">${known?'仅自己可见。更正资料后，经期记录需要重新授权。':'请由本人补全学生资料。女生可以在经期与授权页单独决定是否开始记录。'}</p>
    <button type="submit" class="primary">保存资料</button></form><p role="status"></p></section>
    <section class="card"><h1>背景外观</h1><p class="muted">选择一套预设背景，刷新后也会保留。切换后立即预览。</p>
    <div class="bg-options">
    ${BG_THEMES.map(t=>`<label class="bg-option" data-bg="${t.key}">
      <input type="radio" name="bg" value="${t.key}" ${currentBg===t.key?'checked':''}>
      <span><strong>${esc(t.label)}</strong><small>${esc(t.desc)}</small></span>
    </label>`).join('')}
    </div><p class="muted">可自行在 <code>web/media/</code> 放入图片，并在 <code>web/bg.css</code> 的 <code>--bg-image</code> 中引用，即可为「黄昏」「粉紫」叠加真实照片。</p></section>
    ${profile.has_cycle_history?'<details class="card"><summary>清除个人历史健康记录</summary><p>将删除本人保存的全部经期记录与经期授权。删除后无法恢复。</p><button type="button" data-clear>清除历史经期记录</button></details>':''}</div>`;
  const form = root.querySelector('form');
  const status = root.querySelector('[role="status"]');
  form.onsubmit = async e => {
    e.preventDefault();
    const button = form.querySelector('button');
    const gender = new FormData(form).get('gender');
    button.disabled = true;
    try {
      await api('/api/profile/gender', {gender});
      await ctx.reloadUser();
      const latest = document.querySelector('.profile-page [role="status"]');
      if (latest) latest.textContent = '资料已保存。';
    } catch (error) {status.textContent = error.message;}
    finally {button.disabled = false;}
  };
  for (const option of root.querySelectorAll('.bg-option')) {
    option.addEventListener('click', () => {
      const input = option.querySelector('input');
      if (input.checked) return;
      input.checked = true;
      applyBg(option.dataset.bg);
      for (const other of root.querySelectorAll('.bg-option')) other.classList.toggle('selected', other===option);
    });
  }
  const clear = root.querySelector('[data-clear]');
  if (!clear) return;
  clear.onclick = async () => {
    if (!window.confirm('确认永久清除你的全部历史经期记录与授权？')) return;
    clear.disabled = true;
    try {
      await api('/api/profile/clear-cycle', {confirm:true});
      clear.closest('details').remove();
      status.textContent = '历史经期记录与授权已清除。';
    } catch (error) {status.textContent = error.message;}
    finally {clear.disabled = false;}
  };
}
