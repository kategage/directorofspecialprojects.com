// Shh: click "self" in "self-appointed" and Ayana does the appointing. Click again to undo.
document.querySelectorAll('.appointer').forEach(el => {
  el.addEventListener('click', e => {
    e.preventDefault(); // it sits inside the logo link, so don't go home
    el.textContent = el.textContent === 'self' ? 'ayana' : 'self';
    el.classList.toggle('found', el.textContent === 'ayana');
  });
});
