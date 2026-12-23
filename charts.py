"""Biểu đồ dùng chung cho web và báo cáo HTML."""
import plotly.graph_objects as go
from plotly.io import to_html
from html import escape

from analysis import extreme_pairs, pair_ranking, ranking

REFERENCE_COLOR = '#C2410C'
COMPARISON_COLOR = '#2878A5'
CLOSEST_COLOR = '#15803D'
FARTHEST_COLOR = '#DC2626'
LINE_COLOR = '#94A3B8'


def add_line(fig, coords, i, j, score, color, width, name, legend=True):
    """Vẽ đoạn nối hai tên trong không gian 3D, ghi cosine ở trung điểm."""
    a, b = coords[i], coords[j]
    middle = [(p + q) / 2 for p, q in zip(a, b)]
    x, y, z = ([a[k], middle[k], b[k]] for k in range(3))
    fig.add_trace(go.Scatter3d(x=x, y=y, z=z, mode='lines+text', name=name,
                               legendgroup=name, showlegend=legend,
                               line=dict(color=color, width=width),
                               text=['', f'{score:.4f}', ''], textfont=dict(color=color),
                               hoverinfo='text', hovertext=f'{name}: {score:.4f}'))


def reference_lines(fig, result, reference):
    """Nối tên mốc tới mọi tên khác; đường đến tên gần nhất được tô xanh."""
    rows = ranking(result, reference)
    others_in_legend = False
    for row in rows:
        if abs(row['score'] - rows[0]['score']) < 1e-9:
            add_line(fig, result['coords'], reference, row['index'], row['score'],
                     CLOSEST_COLOR, 9, 'Gần nhất')
        else:
            add_line(fig, result['coords'], reference, row['index'], row['score'],
                     LINE_COLOR, 4, 'Nối từ tên mốc', not others_in_legend)
            others_in_legend = True


def pair_lines(fig, result):
    """Chỉ nối cặp gần nhất và cặp xa nhất."""
    closest, farthest = extreme_pairs(pair_ranking(result))
    for pairs, color, name in [(closest, CLOSEST_COLOR, 'Cặp gần nhất'),
                               (farthest, FARTHEST_COLOR, 'Cặp xa nhất')]:
        for k, pair in enumerate(pairs):
            add_line(fig, result['coords'], pair['a'], pair['b'], pair['score'],
                     color, 9, name, k == 0)


def heatmap(result):
    labels = [f'{i + 1}. {escape(n)}' for i, n in enumerate(result['names'])]
    fig = go.Figure(go.Heatmap(z=result['similarity'], x=labels, y=labels,
                               colorscale='Blues', texttemplate='%{z:.3f}'))
    fig.update_layout(template='plotly_white', title='Ma trận cosine similarity',
                      yaxis=dict(autorange='reversed'),
                      height=max(420, 120 + 35 * len(labels)))
    return fig


def figures(result, reference):
    """Trả về [3D theo tên mốc, 2D, cột cosine, 3D theo cặp, ma trận]."""
    names = result['names']
    coords = result['coords']
    variance = result['variance']
    scores = result['similarity'][reference]
    axes = [f'PC{i+1} ({v*100:.1f}%)' for i, v in enumerate(variance)]
    labels = [escape(n) for n in names]
    fig3, fig2 = go.Figure(), go.Figure()
    for indices, label, color, symbol in [
        ([i for i in range(len(names)) if i != reference], 'Tên so sánh', COMPARISON_COLOR, 'circle'),
        ([reference], 'Tên mốc', REFERENCE_COLOR, 'diamond'),
    ]:
        common = dict(mode='markers+text', text=[labels[i] for i in indices],
                      textposition='top center', name=label,
                      customdata=[scores[i] for i in indices],
                      hovertemplate='%{text}<br>Cosine: %{customdata:.4f}<extra></extra>')
        xy = dict(x=[coords[i][0] for i in indices], y=[coords[i][1] for i in indices])
        fig3.add_trace(go.Scatter3d(**xy, z=[coords[i][2] for i in indices],
                                    marker=dict(size=8, color=color, symbol=symbol), **common))
        fig2.add_trace(go.Scatter(**xy, marker=dict(size=13, color=color, symbol=symbol), **common))
    fig_pairs = go.Figure(fig3)
    reference_lines(fig3, result, reference)
    pair_lines(fig_pairs, result)
    for fig in (fig3, fig2, fig_pairs):
        fig.update_layout(template='plotly_white', paper_bgcolor='#ffffff',
                          font=dict(color='#19283a'), legend=dict(orientation='h', y=-0.15))
    for fig, title in [(fig3, 'PCA 3D · nối từ tên mốc'),
                       (fig_pairs, 'PCA 3D · cặp gần nhất và xa nhất')]:
        fig.update_layout(title=title, height=750, uirevision='camera', margin=dict(l=0, r=0, t=55, b=45),
                          scene=dict(xaxis_title=axes[0], yaxis_title=axes[1],
                                     zaxis_title=axes[2], aspectmode='data'))
    fig2.update_layout(title='PCA 2D', xaxis_title=axes[0], yaxis_title=axes[1])
    order = sorted((i for i in range(len(names)) if i != reference), key=lambda i: scores[i])
    bar = go.Figure(go.Bar(x=[scores[i] for i in order], y=[labels[i] for i in order],
                           orientation='h', text=[f'{scores[i]:.4f}' for i in order],
                           textposition='auto', marker_color=COMPARISON_COLOR))
    bar.update_layout(template='plotly_white', paper_bgcolor='#ffffff',
                      font=dict(color='#19283a'), title='Cosine với ' + labels[reference],
                      xaxis=dict(title='Cosine similarity', range=[-1, 1]),
                      height=max(360, 120 + 30 * len(order)))
    return [fig3, fig2, bar, fig_pairs, heatmap(result)]


def export_html(result, reference, rows):
    figs = figures(result, reference)
    title = escape(result['names'][reference])
    winners = [escape(r['name']) for r in rows if abs(r['score'] - rows[0]['score']) < 1e-9]
    closest, farthest = extreme_pairs(pair_ranking(result))

    def describe(pairs):
        return '; '.join(f'{escape(p["names"][0])} – {escape(p["names"][1])} '
                         f'({p["score"]:.4f})' for p in pairs) or 'không có'

    parts = ['<!doctype html><html lang="vi"><meta charset="utf-8"><title>Kết quả Token3D</title>',
             f'<h1>So sánh với {title}</h1><p>Gần nhất theo cosine: {", ".join(winners)} '
             f'({rows[0]["score"]:.4f})</p>',
             f'<p>Cặp gần nhất: {describe(closest)}<br>Cặp xa nhất: {describe(farthest)}</p>',
             f'<p>Model: {escape(result["model"])}</p><h2>Embedding vector</h2>']
    for name, vector in zip(result['names'], result['vectors']):
        values = ', '.join(f'{x:.6f}' for x in vector)
        parts.append(f'<details><summary>{escape(name)} ({len(vector)} chiều)</summary>'
                     f'<p style="overflow-wrap:anywhere">[{values}]</p></details>')
    for i, fig in enumerate(figs):
        parts.append(to_html(fig, full_html=False, include_plotlyjs=(i == 0)))
    parts.append('</html>')
    return '\n'.join(parts)
