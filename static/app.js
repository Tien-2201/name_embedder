const $ = id => document.getElementById(id);
let fields = ['', '', '', ''];
let mode = 'ref';
let current = null;
let snapshot = null;
let revision = 0;
let busy = false;

function invalidate() {
  revision++;
  snapshot = null;
  $('export').disabled = true;
  $('results').hidden = true;
  $('status').textContent = 'Bấm Phân tích để cập nhật kết quả.';
}

function updateReferences() {
  const selected = Number($('reference').value || 0);
  $('reference').replaceChildren();
  fields.forEach((name, i) => {
    const option = document.createElement('option');
    option.value = i;
    option.textContent = (i === 0 ? 'Tên chính' : 'Tên ' + (i+1)) + (name.trim() ? ' · ' + name.trim() : '');
    $('reference').append(option);
  });
  $('reference').value = Math.min(selected, fields.length - 1);
}

function drawFields() {
  $('fields').replaceChildren();
  fields.forEach((name, i) => {
    const row = document.createElement('div');
    row.className = 'field';
    const label = document.createElement('label');
    label.textContent = i === 0 ? 'Tên chính' : 'Tên ' + (i+1);
    label.htmlFor = 'name' + i;
    const input = document.createElement('input');
    input.type = 'text';
    input.id = 'name' + i;
    input.maxLength = 200;
    input.value = name;
    input.placeholder = i === 0 ? 'Nhập tên của bạn' : 'Nhập tên';
    input.addEventListener('input', () => {
      fields[i] = input.value;
      updateReferences();
      invalidate();
    });
    row.append(label, input);
    if (i > 0 && fields.length > 2) {
      const remove = document.createElement('button');
      remove.textContent = 'Xóa';
      remove.onclick = () => {
        fields.splice(i, 1);
        $('count').value = fields.length;
        $('reference').value = 0;
        drawFields();
        invalidate();
      };
      row.append(remove);
    }
    $('fields').append(row);
  });
  updateReferences();
}

$('resize').onclick = () => {
  const n = Number($('count').value);
  if (!Number.isInteger(n) || n < 2 || n > 100) {
    $('status').textContent = 'Chọn số lượng từ 2 đến 100.';
    return;
  }
  fields = Array.from({length:n}, (_, i) => fields[i] || '');
  drawFields();
  invalidate();
};
$('add').onclick = () => {
  if (fields.length >= 100) return;
  fields.push('');
  $('count').value = fields.length;
  drawFields();
  invalidate();
  $('name' + (fields.length - 1)).focus();
};
$('reference').onchange = invalidate;
$('mainRef').onclick = () => { $('reference').value = 0; invalidate(); };
async function post(url, payload) {
  return fetch(url, {method:'POST', headers:{'Content-Type':'application/json'},
                     body:JSON.stringify(payload)});
}

function addRow(values) {
  const tr = document.createElement('tr');
  values.forEach(value => {
    const td = document.createElement('td');
    td.textContent = value;
    tr.append(td);
  });
  $('ranking').append(tr);
}

const describePairs = pairs => pairs.map(p => p.names.join(' – ') + ' (' + p.score.toFixed(4) + ')').join('; ');

function topNames(rows) {
  return rows.filter(r => Math.abs(r.score - rows[0].score) < 1e-9).map(r => r.name).join(', ') +
    ' · cosine ' + rows[0].score.toFixed(4);
}

function plot(id, figure) {
  Plotly.react(id, figure.data, figure.layout, {responsive:true});
}

// Vẽ phần hiển thị theo chế độ đang chọn. Chỉ vẽ khi khung đã hiện để Plotly lấy đúng kích thước.
function showMode() {
  const data = current;
  const byPairs = mode === 'pairs';
  $('modeRef').classList.toggle('active', !byPairs);
  $('modePairs').classList.toggle('active', byPairs);
  $('refView').hidden = byPairs;
  $('pairView').hidden = !byPairs;
  $('ranking').replaceChildren();
  $('firstColumn').textContent = byPairs ? 'Cặp tên' : 'Tên';
  if (byPairs) {
    $('winner').textContent = 'Cặp gần nhất: ' + describePairs(data.closest) +
      (data.farthest.length ? ' | Cặp xa nhất: ' + describePairs(data.farthest) : '');
    data.pairs.forEach(p => addRow([p.names.join(' – '), p.score.toFixed(4)]));
    plot('matrix', data.plots[4]);
    plot('pca3Pairs', data.plots[3]);
  } else {
    $('winner').textContent = 'Gần nhất với tên mốc ' + data.names[data.reference] + ': ' + topNames(data.rows);
    data.rows.forEach(row => addRow([row.name, row.score.toFixed(4)]));
    plot('bar', data.plots[2]);
    plot('pca3', data.plots[0]);
  }
  plot('pca2', data.plots[1]);
}

function showVectors(data) {
  $('source').textContent = 'Model: ' + data.model + ' · ' + data.dimensions + ' chiều';
  $('vectors').replaceChildren();
  data.names.forEach((name, i) => {
    const box = document.createElement('details');
    const summary = document.createElement('summary');
    summary.textContent = name + ' · ‖v‖ = ' + data.norms[i].toFixed(4) + ' · [' +
      data.vectors[i].slice(0, 5).map(x => x.toFixed(4)).join(', ') + ', …]';
    const area = document.createElement('textarea');
    area.rows = 6;
    area.readOnly = true;
    area.value = JSON.stringify(data.vectors[i]);
    box.append(summary, area);
    $('vectors').append(box);
  });
}

function showResult(data) {
  current = data;
  $('mainWinner').textContent = 'Người gần với ' + data.names[0] + ' nhất: ' + topNames(data.main_rows);
  $('details').textContent = 'PCA 3 thành phần giữ ' +
    (data.variance.reduce((a,b) => a+b, 0)*100).toFixed(1) + '% phương sai.';
  showVectors(data);
  $('results').hidden = false;
  showMode();
}

const PLOT_HEIGHT = 750;

// Phóng to khung 3D phủ kín cửa sổ; bấm lại hoặc nhấn Esc để thu nhỏ.
function setZoom(viewer, zoomed) {
  viewer.classList.toggle('zoomed', zoomed);
  document.body.classList.toggle('no-scroll', zoomed);
  viewer.querySelector('.zoom').textContent = zoomed ? '✕ Thu nhỏ (Esc)' : '⛶ Phóng to';
  const height = zoomed ? window.innerHeight - 80 : PLOT_HEIGHT;
  Plotly.relayout(viewer.querySelector('.plot'), {height, autosize:true})
    .then(Plotly.Plots.resize);
}

document.querySelectorAll('.viewer').forEach(viewer => {
  viewer.querySelector('.zoom').onclick = () => setZoom(viewer, !viewer.classList.contains('zoomed'));
});
document.addEventListener('keydown', event => {
  const viewer = document.querySelector('.viewer.zoomed');
  if (viewer && event.key === 'Escape') setZoom(viewer, false);
});
window.addEventListener('resize', () => {
  const viewer = document.querySelector('.viewer.zoomed');
  if (viewer) setZoom(viewer, true);
});

$('modeRef').onclick = () => { mode = 'ref'; showMode(); };
$('modePairs').onclick = () => { mode = 'pairs'; showMode(); };
$('downloadVectors').onclick = () => {
  const content = current.names.map((name, i) => ({name, embedding:current.vectors[i]}));
  save(new Blob([JSON.stringify(content, null, 2)], {type:'application/json'}), 'embedding_vectors.json');
};

function save(blob, filename) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

$('compute').onclick = async () => {
  if (busy) return;
  const names = fields.map(n => n.trim());
  if (names.some(n => !n)) {
    $('status').textContent = 'Vui lòng nhập đủ tên.';
    return;
  }
  const payload = {names, reference:Number($('reference').value)};
  const version = revision;
  busy = true;
  $('compute').disabled = true;
  $('status').textContent = 'Đang phân tích. Lần đầu có thể cần tải model…';
  try {
    const response = await post('/api/analyze', payload);
    const data = await response.json();
    if (version !== revision) {
      $('status').textContent = 'Tên đã thay đổi. Vui lòng phân tích lại.';
      return;
    }
    if (!response.ok) throw new Error(data.error || 'Lỗi phân tích');
    showResult(data);
    snapshot = payload;
    $('export').disabled = false;
    $('status').textContent = 'Đã phân tích.';
  } catch (error) {
    snapshot = null;
    $('export').disabled = true;
    $('results').hidden = true;
    $('status').textContent = error.message;
  } finally {
    busy = false;
    $('compute').disabled = false;
  }
};

$('export').onclick = async () => {
  if (!snapshot) return;
  $('export').disabled = true;
  try {
    const response = await post('/api/export', snapshot);
    if (!response.ok) throw new Error((await response.json()).error || 'Lỗi xuất');
    save(await response.blob(), 'ket_qua_token3d.html');
  } catch (error) {
    $('status').textContent = error.message;
  } finally {
    $('export').disabled = !snapshot;
  }
};
drawFields();
