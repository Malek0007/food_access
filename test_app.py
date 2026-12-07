"""Regression checks for the Dash callback interactions."""

import base64
import unittest

import numpy as np

import app
from preprocessing import prepare


STATE_OUTPUTS = [
    {'id': 'state', 'property': 'value'},
    {'id': 'metric', 'property': 'value'},
    {'id': 'dual', 'property': 'value'},
]
UPDATE_OUTPUTS = [
    {'id': component, 'property': prop}
    for component, prop in [
        ('map', 'figure'),
        ('ranking', 'figure'),
        ('scatter', 'figure'),
        ('scatter', 'clickData'),
        ('table', 'data'),
        ('kpis', 'children'),
        ('scatter-context', 'children'),
    ]
]
DETAIL_OUTPUTS = [
    {'id': 'county-detail', 'property': 'children'},
    {'id': 'table', 'property': 'style_data_conditional'},
]


def decode_array(value):
    if isinstance(value, dict) and 'bdata' in value:
        return np.frombuffer(base64.b64decode(value['bdata']), dtype=np.dtype(value['dtype']))
    return np.asarray(value)


class DashboardCallbackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = app.app.server.test_client()
        cls.counties, cls.states, cls.thresholds = prepare()

    def invoke(self, key, outputs, inputs, changed):
        response = self.client.post('/_dash-update-component', json={
            'output': key,
            'outputs': outputs,
            'inputs': inputs,
            'state': [],
            'changedPropIds': [changed],
        })
        self.assertEqual(response.status_code, 200, response.get_data(as_text=True))
        return response.get_json()['response']

    def update(self, metric='EVR', state='', dual=None):
        return self.invoke(
            '..map.figure...ranking.figure...scatter.figure...scatter.clickData...table.data...kpis.children...scatter-context.children..',
            UPDATE_OUTPUTS,
            [
                {'id': 'metric', 'property': 'value', 'value': metric},
                {'id': 'state', 'property': 'value', 'value': state},
                {'id': 'dual', 'property': 'value', 'value': dual or []},
            ],
            'metric.value',
        )

    def test_local_map_metric_selection_and_county_updates(self):
        evr = self.update('EVR')
        tvr = self.update('TVR')
        evr_map = evr['map']['figure']['data'][0]
        tvr_map = tvr['map']['figure']['data'][0]

        self.assertEqual(evr_map['locationmode'], 'geojson-id')
        self.assertEqual(len(evr_map['geojson']['features']), 51)
        np.testing.assert_array_equal(decode_array(evr_map['z']), self.states.EVR)
        np.testing.assert_array_equal(decode_array(tvr_map['z']), self.states.TVR)
        self.assertFalse(np.array_equal(decode_array(evr_map['z']), decode_array(tvr_map['z'])))

        selected = self.update('EVR', 'Mississippi')
        self.assertEqual(len(selected['table']['data']), 82)
        self.assertEqual(len(selected['map']['figure']['data']), 2)
        self.assertEqual(selected['map']['figure']['data'][1]['locations'], ['MS'])
        self.assertEqual(sum(len(decode_array(trace['x'])) for trace in selected['scatter']['figure']['data']), 82)
        cards = selected['kpis']['children']
        values = [card['props']['children'][1]['props']['children'] for card in cards]
        self.assertEqual(values, ['82', '48', '0.80713', '82'])
        self.assertIn('EVR ≥ 29.58% · TVR ≥ 3.88%', selected['scatter-context']['children'])

        dual = self.update('EVR', 'Mississippi', ['yes'])
        self.assertEqual(len(dual['table']['data']), 48)
        self.assertEqual(sum(len(decode_array(trace['x'])) for trace in dual['scatter']['figure']['data']), 48)

        county = dual['table']['data'][0]
        detail = self.invoke(
            '..county-detail.children...table.style_data_conditional..',
            DETAIL_OUTPUTS,
            [
                {'id': 'scatter', 'property': 'clickData', 'value': {'points': [{'customdata': [county['id']]}]}},
                {'id': 'table', 'property': 'data', 'value': dual['table']['data']},
            ],
            'scatter.clickData',
        )
        self.assertIn(county['county'], detail['county-detail']['children'])
        self.assertIn('Mississippi', detail['county-detail']['children'])
        self.assertIn('{county} =', detail['table']['style_data_conditional'][-1]['if']['filter_query'])

    def test_map_ranking_state_selection_and_reset(self):
        map_click = self.invoke(
            '..state.value...metric.value...dual.value..',
            STATE_OUTPUTS,
            [
                {'id': 'map', 'property': 'clickData', 'value': {'points': [{'customdata': ['Mississippi', 28.78, 3.81]}]}},
                {'id': 'ranking', 'property': 'clickData', 'value': None},
                {'id': 'reset', 'property': 'n_clicks', 'value': 0},
            ],
            'map.clickData',
        )
        self.assertEqual(map_click['state']['value'], 'Mississippi')

        bar_click = self.invoke(
            '..state.value...metric.value...dual.value..',
            STATE_OUTPUTS,
            [
                {'id': 'map', 'property': 'clickData', 'value': None},
                {'id': 'ranking', 'property': 'clickData', 'value': {'points': [{'customdata': ['Alaska', 13.82, 4.98]}]}},
                {'id': 'reset', 'property': 'n_clicks', 'value': 0},
            ],
            'ranking.clickData',
        )
        self.assertEqual(bar_click['state']['value'], 'Alaska')

        reset = self.invoke(
            '..state.value...metric.value...dual.value..',
            STATE_OUTPUTS,
            [
                {'id': 'map', 'property': 'clickData', 'value': None},
                {'id': 'ranking', 'property': 'clickData', 'value': None},
                {'id': 'reset', 'property': 'n_clicks', 'value': 1},
            ],
            'reset.n_clicks',
        )
        self.assertEqual(reset['state']['value'], '')
        self.assertEqual(reset['metric']['value'], 'EVR')
        self.assertEqual(reset['dual']['value'], [])


if __name__ == '__main__':
    unittest.main()
