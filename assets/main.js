// Entry that exposes Lucide from npm and ensures icons are rendered
import * as lucideModule from 'lucide';
const luc = lucideModule.default || lucideModule;
window.lucide = luc;

function init() {
  try { luc.createIcons({ 'stroke-width': 1.5, 'width': 20, 'height': 20 }); } catch (e) {}
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', init);
} else {
  init();
}

// Expose for debugging
export default luc;