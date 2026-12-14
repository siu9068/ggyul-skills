function secExtra(d) {
  if (!d.classes) {
    var rows = d.rows.map(function(row) {
      return h('tr', null, row.cells.map(function(cell) { return h('td', null, rich(cell)); }));
    });
    return [h('div', {class:'panel'}, table(d.headers, rows)), ev(d)];
  }

  var stage = h('div', {class:'erd classes'}), boxes = new Map();
  function members(items) {
    return items && items.length && h('ul', {class:'members'}, items.map(function(name) {
      return h('li', null, h('code', null, name));
    }));
  }
  d.classes.forEach(function(item) {
    var box = h('div', {class:'tbl', tabindex:'0'},
      h('div', {class:'tbl-h'}, h('code', null, item.name)),
      members(item.fields), members(item.methods));
    boxes.set(item.name, box);
    stage.append(box);
  });
  var edges = (d.relations || []).map(function(rel) {
    return {from:rel.from, to:rel.to, label:rel.label};
  });
  var wires = wire(stage, edges, function(name) { return boxes.get(name); }, Array.from(boxes.values()));
  boxes.forEach(function(box, name) { hoverable(box, wires, name); });
  return [big(h('div', {class:'panel erd-wrap'}, stage)), ev(d)];
}
