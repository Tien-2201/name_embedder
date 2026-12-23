"""Ứng dụng web so sánh tên bằng embedding."""
import json
import logging
from io import BytesIO

from flask import Flask, jsonify, render_template, request, send_file
from plotly.utils import PlotlyJSONEncoder
from plotly.offline import get_plotlyjs
from functools import lru_cache
from flask import Response

from analysis import analyze, extreme_pairs, pair_ranking, ranking
from charts import export_html, figures

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 64 * 1024


@app.get('/')
def index():
    return render_template('index.html')


@lru_cache(maxsize=1)
def plotly_source():
    return get_plotlyjs()


@app.get('/plotly.js')
def plotly_js():
    return Response(plotly_source(), mimetype='application/javascript')


def get_result():
    payload = request.get_json()
    if not isinstance(payload, dict):
        raise ValueError('Dữ liệu không hợp lệ.')
    result = analyze(payload.get('names'))
    reference = payload.get('reference', 0)
    rows = ranking(result, reference)
    return result, reference, rows


@app.post('/api/analyze')
def api_analyze():
    try:
        result, ref, rows = get_result()
        plots = [json.loads(json.dumps(f, cls=PlotlyJSONEncoder)) for f in figures(result, ref)]
        pairs = pair_ranking(result)
        closest, farthest = extreme_pairs(pairs)
        return jsonify(names=result['names'], rows=rows, plots=plots,
                       main_rows=ranking(result, 0), pairs=pairs,
                       closest=closest, farthest=farthest,
                       vectors=result['vectors'], norms=result['norms'],
                       dimensions=len(result['vectors'][0]), variance=result['variance'],
                       reference=ref, model=result['model'])
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    except Exception:
        logging.exception('Phân tích thất bại')
        return jsonify(error='Không thể phân tích. Kiểm tra model và kết nối mạng.'), 500


@app.post('/api/export')
def api_export():
    try:
        result, ref, rows = get_result()
        data = export_html(result, ref, rows).encode('utf-8')
        return send_file(BytesIO(data), mimetype='text/html', as_attachment=True,
                         download_name='ket_qua_token3d.html')
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    except Exception:
        logging.exception('Xuất kết quả thất bại')
        return jsonify(error='Không thể xuất kết quả.'), 500


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=False)
