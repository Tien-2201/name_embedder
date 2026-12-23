import unittest
from unittest.mock import patch

import numpy as np

from analysis import analyze_vectors, extreme_pairs, pair_ranking, ranking, validate_names
from app import app


class AnalysisTests(unittest.TestCase):
    def setUp(self):
        self.names = ['An', 'Bình', 'Chi', 'Dũng']
        self.vectors = np.array([[1, 0, 0], [0.8, 0.6, 0],
                                 [0, 1, 0], [0, 0, 1]])

    def test_cosine_and_ranking(self):
        result = analyze_vectors(self.names, self.vectors)
        self.assertAlmostEqual(result['similarity'][0][1], 0.8)
        self.assertEqual(ranking(result, 0)[0]['name'], 'Bình')
        self.assertEqual(len(result['coords'][0]), 3)
        self.assertAlmostEqual(sum(result['variance']), 1)

    def test_small_and_identical_vectors(self):
        result = analyze_vectors(['An', 'Bình'], np.array([[1, 0, 0], [1, 0, 0]]))
        self.assertEqual(result['variance'], [0, 0, 0])
        result = analyze_vectors(['An', 'Bình'], self.vectors[:2])
        self.assertEqual(result['coords'][0][2], 0)

    def test_validation(self):
        for names in [None, ['An'], ['An', 'an'], ['An', ' '], ['An', 2]]:
            with self.assertRaises(ValueError):
                validate_names(names)
        with self.assertRaises(ValueError):
            analyze_vectors(self.names, np.zeros((4, 3)))

    def test_api_and_export(self):
        result = analyze_vectors(self.names, self.vectors)
        client = app.test_client()
        self.assertEqual(client.get('/').status_code, 200)
        with patch('app.analyze', return_value=result):
            payload = {'names': self.names, 'reference': 0}
            response = client.post('/api/analyze', json=payload)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json['rows'][0]['name'], 'Bình')
            self.assertEqual(len(response.json['plots']), 5)
            export = client.post('/api/export', json=payload)
            self.assertEqual(export.status_code, 200)
            self.assertIn('PCA 3D', export.data.decode('utf-8'))
            self.assertEqual(client.post('/api/analyze', json={**payload, 'reference': 99}).status_code, 400)

    def test_closest_and_farthest_pairs(self):
        closest, farthest = extreme_pairs(pair_ranking(analyze_vectors(self.names, self.vectors)))
        self.assertEqual([p['names'] for p in closest], [['An', 'Bình']])
        self.assertEqual(len(farthest), 4)  # bốn cặp vuông góc bằng điểm
        two = analyze_vectors(['An', 'Bình'], self.vectors[:2])
        self.assertEqual(extreme_pairs(pair_ranking(two))[1], [])

    def test_invalid_names_api(self):
        self.assertEqual(app.test_client().post('/api/analyze', json={'names': ['An']}).status_code, 400)


if __name__ == '__main__':
    unittest.main()
