'use strict';

// Labels rendered without i18next in Vortex 2.11 and 2.12.
const actions = [
  'History', 'Categories', 'Manage categories', 'Manage Rules', 'Reset to manifest',
  'Download Crimson Sharp + Setup', 'Download Definitive Mod Manager', 'Download Ultimate ASI Loader',
  'Download Save Editor', 'Open Config File', 'Open Save Folder', 'Open PCGamingWiki Page',
  'Open Nexus Mods Page', 'Open SteamDB Page', 'View Changelog', 'Submit Bug Report',
  'Open Downloads Folder', 'Open Mod Staging Folder', 'Open Game Folder', 'Open Game Mods Folder',
];
const spine = ['Home', 'Games', 'Notifications', 'Downloads'];
const windowControls = ['Minimize', 'Maximize', 'Restore', 'Close'];
const categoryActions = ['Edit', 'Delete', 'New Sub-Category', 'Expand/Collapse'];
const categoryNames = ['Miscellaneous', 'Cheats', 'Overhauls', 'Visuals and Graphics',
  'Weapons', 'Production', 'Enemies', 'Events', 'Audio', 'Models and Textures',
  'User Interface', 'Utilities', 'Animals', 'Armour and Clothing', 'Factions', 'Items',
  'Mod Packs', 'Power', 'Security', 'Storyteller', 'Temperature', 'Traders'];
const categoryField = '.nxm-field-control:has([data-testid="mod-property-category-action"])';
const sort = ['Recently Listed', 'Most Endorsed', 'Highest Rated', 'Most Downloaded'];
const tile = ['Add collection', 'Added', 'Log in to add', 'View page', 'Log in to add collections'];
const lessons = [
  'Manage your game', 'Link your account and add games.', 'Browse & install mods',
  'Install mods through Vortex.', 'Using Profiles in Vortex', 'Learn how to use Vortex profiles.',
];

const rules = [
  ['.nxm-toolbar, [role="menu"] .nxm-dropdown-item-label', actions],
  ['[data-testid="spine"] button', spine],
  ['.nxm-tooltip-body.nxm-tooltip-content', [...actions, ...spine, ...categoryActions, ...windowControls]],
  ['.categories-dialog [data-testid^="category-"]', [...categoryActions, 'Save', 'Cancel']],
  ['.categories-dialog input, .categories-dialog label',
    ['Filter categories', 'Filter categories...', 'Rename category', 'Add subcategory']],
  ['.categories-dialog [title^="Category ID:"]', categoryNames],
  ['[data-testid="mod-details-scroll-area"] .nxm-pill-label, [role="listitem"] .nxm-pill-label',
    [...categoryNames, 'AI Media', 'AI-Generated Content', 'Translation', 'English', 'Utilities for Players']],
  ['.blocker-text', ['Installing Game, Vortex will restart upon completion.']],
  ['[data-testid="window-titlebar"] button', windowControls],
  ['[data-testid="collection-tile"] .border-t .text-danger-strong', ['Adult']],
  ['[data-testid="collection-tile"] button', tile],
  ['#tabcontent-collections .nxm-dropdown button, [role="listbox"] .nxm-dropdown-item-label', sort],
  ['[data-testid="window-titlebar"] .text-neutral-subdued.shrink-9999', ['Default']],
  ['.overlay-onboarding', lessons],
];
const conflictKeys = new Set([
  "Setting rules between conflicting mods will decide which mod's files \"win\" the conflict by loading after the other conflicting files.",
  "You can think of it like the \"winning\" mod overriding the other mod, only that you can always come back and flip the rule without having to reinstall your mods.",
  "When it comes to deciding which mod should go after the other, there are a few things to consider.",
  "It is strongly advised to:",
  "Load patches and options after their base mod",
  "Load mods depending on others after their dependency",
  "The following is generally advised, but may not always produce the desired results:",
  "Load newer mods after older ones. (\"Use Suggestions\" is based on this principle)",
  "Load lesser known mods after very popular ones",
  "Load the mods you care most about after the ones you can live without"
]);
const attributes = ['aria-label', 'title', 'placeholder'];
const optionLabel = '[role="listbox"] .nxm-dropdown-item-label';
const scope = rules.map(([selector]) => selector).concat('#dialog-info p', '#dialog-info li', '.nxm-dropdown-item-pin', categoryField + ' .nxm-dropdown', optionLabel).join(', ');

// Filter the rendered tree by ID so matching both names never changes a stored category.
function categorySearch(document, translate, getCategories) {
  const fold = text => text.trim().toLowerCase().normalize('NFD')
    .replace(/\p{M}/gu, '').replace(/ı/g, 'i');
  let field, dialog, message, original;
  const opened = new Set();
  const rowSelector = '[title^="Category ID:"]';
  function refresh() {
    const next = document.querySelector('.categories-dialog');
    if (next !== dialog) {
      clear();
      dialog = next;
    }
    if (!dialog) return;
    if (!field) {
      original = [...dialog.querySelectorAll('input')].find(input =>
        ['Filter categories...', translate('Filter categories...')].includes(input.placeholder));
      if (!original) return;
      field = original.cloneNode(false);
      field.removeAttribute('id');
      field.setAttribute('aria-label', translate('Filter categories'));
      field.placeholder = translate('Filter categories...');
      // Keep the React-controlled input empty so it supplies all eligible rows.
      original.style.display = 'none';
      original.after(field);
      message = document.createElement('p');
      message.setAttribute('role', 'status');
      field.closest('.nxm-field-control').parentElement.parentElement.after(message);
      field.addEventListener('input', refresh);
    }
    const query = fold(field.value);
    const categories = getCategories();
    const visible = new Set(), ancestors = new Set();
    if (query) for (const [id, category] of Object.entries(categories)) {
      const name = category.name || '';
      if (![name, categoryNames.includes(name) ? translate(name) : ''].some(s => fold(s).includes(query))) continue;
      visible.add(id);
      let parent = category.parentCategory;
      while (parent != null && !ancestors.has(String(parent))) {
        parent = String(parent);
        ancestors.add(parent);
        visible.add(parent);
        parent = categories[parent]?.parentCategory;
      }
    }
    let matches = 0;
    for (const label of dialog.querySelectorAll(rowSelector)) {
      const id = /^Category ID: (.+?) - Order /.exec(label.title)?.[1];
      const row = label.closest('.rounded-sm.border');
      if (!row || !id) continue;
      row.toggleAttribute('data-tr-search-hidden', !!query && !visible.has(id));
      if (visible.has(id)) matches++;
      const button = row.firstElementChild?.querySelector('[data-testid="category-expand"]');
      if (!button) continue;
      const collapsed = !!button.querySelector('[data-symbol="chevron_right"]');
      if (ancestors.has(id) && collapsed && !opened.has(id)) {
        opened.add(id);
        button.click();
      } else if (!ancestors.has(id) && opened.delete(id) && !collapsed) button.click();
    }
    const feedback = query && !matches && dialog.querySelector(rowSelector)
      ? translate('No categories matching "{{searchTerm}}"', {searchTerm: field.value}) : '';
    if (message.textContent !== feedback) message.textContent = feedback;
    message.hidden = !feedback;
  }
  function clear() {
    if (dialog?.isConnected) {
      if (field) { field.value = ''; refresh(); }
      dialog.querySelectorAll('[data-tr-search-hidden]').forEach(row => row.removeAttribute('data-tr-search-hidden'));
    }
    if (original) original.style.removeProperty('display');
    field?.remove();
    message?.remove();
    field = original = message = undefined;
    opened.clear();
  }
  return { refresh, clear };
}

function attach(document, translate, getCategories) {
  // Track only changes in this window. Restore the exact original when the language changes.
  const saved = new Map();
  function write(node, attribute, source, value) {
    if (source === value) return;
    const values = saved.get(node) || new Map();
    values.set(attribute, { source, value });
    saved.set(node, values);
    if (attribute) node.setAttribute(attribute, value);
    else node.data = value;
  }

  function translated(source, element) {
    const key = source.trim();
    if (!key) return source;
    const option = element.closest(optionLabel);
    const picker = option && document.getElementById(option.closest('[role="listbox"]').getAttribute('aria-labelledby'));
    if (element.closest(categoryField + ' .nxm-dropdown') || picker?.closest(categoryField)) {
      const parts = key.split(' --> ');
      if (parts.some(part => categoryNames.includes(part))) {
        return parts.map(part => categoryNames.includes(part) ? translate(part) : part).join(' › ');
      }
    }
    if (conflictKeys.has(key) && element.closest('#dialog-info p, #dialog-info li')) {
      return source.replace(key, () => translate(key));
    }
    for (const [selector, keys] of rules) {
      if (keys.includes(key) && element.closest(selector)) return source.replace(key, () => translate(key));
    }
    return source;
  }

  function updateAttribute(element, name) {
    const source = element.getAttribute(name);
    if (!source) return;
    let value = translated(source, element);
    if (name === 'aria-label' && element.matches('.nxm-dropdown-item-pin')) {
      // Vortex interpolates the registered English action into its translated pin label.
      for (const action of actions) {
        if (source.endsWith(': ' + action)) {
          value = source.slice(0, -action.length) + translate(action);
          break;
        }
      }
    }
    write(element, name, source, value);
  }

  function visit(node) {
    if (node.nodeType === 3) {
      if (node.parentElement) write(node, '', node.data, translated(node.data, node.parentElement));
      return;
    }
    if (node.nodeType !== 1 || node.closest('svg, textarea, [contenteditable="true"]')) return;
    for (const name of attributes) updateAttribute(node, name);
    for (const child of node.childNodes) visit(child);
  }

  function scan(node) {
    if (node.nodeType === 3 || node.nodeType === 1 && node.closest(scope)) visit(node);
    else if (node.nodeType === 1) node.querySelectorAll(scope).forEach(visit);
  }

  scan(document.body);
  const search = categorySearch(document, translate, getCategories);
  search.refresh();
  const observer = new MutationObserver(records => {
    let removed = false;
    for (const record of records) {
      if (record.type === 'childList') {
        record.addedNodes.forEach(scan);
        if (record.removedNodes.length) removed = true;
      } else if (record.type === 'characterData') visit(record.target);
      else updateAttribute(record.target, record.attributeName);
    }
    if (removed) for (const node of saved.keys()) if (!node.isConnected) saved.delete(node);
    if (records.some(record => record.target.closest?.('.categories-dialog') ||
      [...record.addedNodes, ...record.removedNodes].some(n => n.nodeType === 1 &&
        (n.matches('.categories-dialog') || n.querySelector('.categories-dialog'))))) search.refresh();
  });
  observer.observe(document.body, {
    subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: attributes,
  });
  // The source video covers contain English lettering baked into the thumbnails.
  // Keep the card, keyboard/click behaviour, original media URLs and duration.
  const style = document.createElement('style');
  const covers = [
    ['Nn4fLIbe7mU', 'Vortex’e giriş'],
    ['MxmZNONcSVU', 'Mod indirme'],
    ['tNfA0iZ7kgw', 'Profil kullanımı'],
  ];
  style.textContent = covers.map(([id, title]) => {
    const cover = '.onboarding-card-image-container:has(> img[src*="/' + id + '/"])';
    return cover + ' img {visibility:hidden} ' + cover + '::after {content:' +
      JSON.stringify('▶  ' + title) + ';position:absolute;inset:0;display:grid;place-items:center;' +
      'background:var(--surface-mid,#24364a);color:var(--neutral-strong,#f3f5f7);' +
      'border:1px solid currentColor;border-radius:3px;' +
      'font-family:inherit;font-weight:600;font-size:1.15em;pointer-events:none}';
  }).join('\n');
  style.textContent += '\n.categories-dialog [data-tr-search-hidden]{display:none!important}';
  document.head.appendChild(style);
  return () => {
    observer.disconnect();
    search.clear();
    style.remove();
    for (const [node, values] of saved) {
      for (const [name, { source, value }] of values) {
        if (name && node.getAttribute(name) === value) node.setAttribute(name, source);
        if (!name && node.data === value) node.data = source;
      }
    }
    saved.clear();
  };
}

module.exports = function init(context) {
  context.once(() => {
    const i18n = context.api.getI18n();
    let detach;
    function onLanguage(language) {
      if (detach) detach();
      detach = /^tr(?:-|$)/i.test(language) && document.body
        ? attach(document, (key, variables) => context.api.translate(key, { ns: 'common', ...variables }), () => {
          const state = context.api.getState();
          const game = require('vortex-api').selectors.activeGameId(state);
          return state.persistent.categories?.[game] || {};
        })
        : undefined;
    }
    i18n.on('languageChanged', onLanguage);
    onLanguage(i18n.language);
    window.addEventListener('unload', () => {
      i18n.off('languageChanged', onLanguage);
      if (detach) detach();
    }, { once: true });
  });
  return true;
};

