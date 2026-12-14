async () => {
  const all = (node, selector) => [...node.querySelectorAll(selector)];
  const frame = () => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
  const result = {text: [], diagrams: 0, decisions: 0, routes: [], tables: [], columns: [],
                  steps: 0, screens: [], quiz: 0, views: {}, missingPaths: [], overflow: []};
  const nav = all(document, '.nav a[data-s]');
  if (!nav.length) result.text.push(document.body.innerText);
  for (const link of nav) {
    const id = link.dataset.s, section = document.getElementById(id);
    link.click();
    await frame();
    if (!section || section.hidden || !section.getClientRects().length) throw Error('Missing section ' + id);
    if (document.documentElement.scrollWidth > innerWidth + 1) result.overflow.push(id);
    const selector = {process:'.pgroups .tab, .side-i', states:'.tabs .tab, .side-i', data:'.cl, .side-i'}[id];
    const tabs = selector ? all(section, selector) : [];
    result.views[id] = 0;
    for (const tab of tabs.length ? tabs : [null]) {
      if (tab) { tab.click(); await frame(); }
      const children = id === 'process' ? all(section,'.own .tab').length : 0;
      for (let i=0; i<Math.max(1,children); i++) {
        if (i) { all(section,'.own .tab')[i].click(); await frame(); }
        result.views[id]++;
        result.text.push(section.innerText);
        for (const svg of all(section, 'svg.wires')) {
          if (!svg.getClientRects().length) continue;
          const paths = all(svg,'path.ep');
          if (paths.some(p => !p.getAttribute('d') || p.getTotalLength() <= 0)) result.missingPaths.push(id);
          if (paths.some(p => p.getAttribute('d') && p.getTotalLength() > 0)) result.diagrams++;
        }
        result.decisions += all(section,'.fc.decision').length;
        result.diagrams += all(section,'.seq').filter(s => s.querySelector('.seq-r')).length;
        for (const btn of all(section,'.tbl-h:is(button), .seq-r')) {
          btn.click();
          const drawer = document.querySelector('.drawer[aria-hidden="false"]');
          if (!drawer) throw Error('Missing detail for ' + btn.textContent);
          result.text.push(drawer.innerText);
          if (btn.matches('.tbl-h')) {
            const name = btn.querySelector('code').textContent;
            result.tables.push(name);
            for (const row of all(drawer.querySelector('table'),'tbody tr')) {
              const col = row.cells[0].querySelector('code').textContent;
              const fk = row.cells[2].querySelector(':scope > code:last-of-type')?.textContent;
              result.columns.push([name+'.'+col, row.cells[1].textContent,
                Boolean(row.cells[0].querySelector('.k:not(.fk)')), fk?.startsWith('→ ') ? fk.slice(2) : '']);
            }
          } else result.steps++;
          drawer.querySelector('.x').click();
        }
        for (const btn of all(section,'.scr')) {
          btn.click();
          result.text.push(section.querySelector('.mock').innerText);
          result.screens.push(section.querySelector('.mock-bar code').textContent);
        }
      }
    }
    for (const row of all(section,'.api tr:not(.grp)')) {
      const method = row.querySelector('.m'), path = row.querySelector('.rowbtn code');
      if (method && path && row.getClientRects().length) result.routes.push(method.textContent+' '+path.textContent);
    }
    while (section.querySelector('.quiz .choice:not(:disabled)')) {
      section.querySelector('.choice').click();
      if (!section.querySelector('.choice.right') || !section.querySelector('.why')) throw Error('Quiz feedback');
      result.text.push(section.querySelector('.quiz').innerText);
      result.quiz++;
      section.querySelector('.quiz .pri').click();
    }
  }
  result.text = result.text.join(' ').replace(/\s+/g,' ');
  return result;
}
