from dash import Dash, dcc, html, dash_table, Input, Output, ctx, no_update
from preprocessing import prepare, county_subset
from visualizations import map_figure, ranking_figure, scatter_figure, LABEL

X,S,Q=prepare()
app=Dash(__name__,title='Food Access Explorer')
server = app.server
CONFIG = {
    'displaylogo': False,
    'responsive': True,
    'toImageButtonOptions': {
        'format': 'png',
        'scale': 2
    }
}
COLS=[{'name':'County','id':'county'},{'name':'State','id':'state'},{'name':'EVR (%)','id':'EVR','type':'numeric'},{'name':'TVR (%)','id':'TVR','type':'numeric'},{'name':'Affected residents','id':'residents','type':'numeric'},{'name':'Affected housing units','id':'units','type':'numeric'}]

def panel(title,desc,children):
    return html.Section([html.H2(title),html.P(desc,className='sub'),*children],className='panel')

def card(label,value):return html.Div([html.Div(label,className='label'),html.Strong(value)],className='kpi')

app.layout=html.Main([
    html.Header([html.Div('USDA FOOD ACCESS · HISTORICAL ANALYSIS',className='eyebrow'),html.H1('Food Access Explorer'),html.P('Economic and transportation barriers across U.S. states and counties'),html.Div('Historical snapshot  •  Fixed supermarket distance: 1 mile  •  Version 1',className='context')]),
    html.Div([html.Div([html.Label('Vulnerability indicator'),dcc.Dropdown(id='metric',options=[{'label':LABEL[k],'value':k} for k in LABEL],value='EVR',clearable=False)]),html.Div([html.Label('Geography'),dcc.Dropdown(id='state',options=[{'label':'All states and DC','value':''}]+[{'label':s,'value':s} for s in sorted(S.state)],value='',clearable=False)]),dcc.Checklist(id='dual',options=[{'label':' High dual vulnerability only','value':'yes'}],value=[]),html.Button('Reset selection',id='reset',n_clicks=0)],className='controls'),
    html.Div(id='kpis',className='kpis'),
    html.Div([panel('A. Geographical distribution','Click a state to update county-level views. Darker blue indicates higher rates.',[dcc.Graph(id='map',config=CONFIG,style={'height':'360px'})]),panel('B. State ranking','Click a bar to select a state. Scroll to see all 51 jurisdictions.',[html.Div(dcc.Graph(id='ranking',config=CONFIG),className='rank-scroll')]),panel('C. County-level relationship','Each point represents one county. Dashed lines are fixed national county-level 75th percentiles.',[html.Div(id='scatter-context',className='note'),dcc.Graph(id='scatter',config=CONFIG,className='scatter-chart',style={'height':'400px'}),html.Div(id='county-detail',className='detail')]),panel('D. County details','Sort by a column or filter by state, county or numeric values. Rates and counts use different units.',[dash_table.DataTable(id='table',columns=COLS,data=[],page_size=10,sort_action='native',filter_action='native',style_table={'overflowX':'auto'},style_cell={'fontFamily':'Arial','fontSize':12,'textAlign':'right','padding':'9px','whiteSpace':'normal','height':'auto'},style_cell_conditional=[{'if':{'column_id':c},'textAlign':'left'} for c in ['county','state']],style_header={'backgroundColor':'#E9EFF4','fontWeight':'bold','color':'#17324D'},style_data_conditional=[{'if':{'row_index':'odd'},'backgroundColor':'#F6F8FA'}],export_format='csv')])],className='grid'),
    html.Footer(['Source: CORGIS Food Access CSV, derived from USDA ERS data. Population and housing reference: 2010 Census. ',html.Br(),'EVR = affected low-income residents / total population; TVR = affected housing units without vehicles / occupied housing units. Relative screening criteria are not USDA designations. Use the chart camera icons to export PNGs; use your browser screenshot tool for the complete dashboard.'])
],className='shell')

@app.callback(Output('state','value'),Output('metric','value'),Output('dual','value'),Input('map','clickData'),Input('ranking','clickData'),Input('reset','n_clicks'),prevent_initial_call=True)
def coordinate_state(map_click,bar_click,reset):
    if ctx.triggered_id=='reset':return '', 'EVR', []
    click=map_click if ctx.triggered_id=='map' else bar_click
    if not click or not click.get('points'):return no_update,no_update,no_update
    point=click['points'][0]
    state=point.get('customdata',[None])[0]
    if state not in set(S.state):return no_update,no_update,no_update
    return state,no_update,no_update

@app.callback(Output('map','figure'),Output('ranking','figure'),Output('scatter','figure'),Output('scatter','clickData'),Output('table','data'),Output('kpis','children'),Output('scatter-context','children'),Input('metric','value'),Input('state','value'),Input('dual','value'))
def update(metric,state,dual):
    all_in_scope=county_subset(X,state)
    visible=county_subset(X,state,'yes' in (dual or []))
    tab=visible.sort_values(['dual','EVR','TVR'],ascending=False)[['id','county','state','EVR','TVR','residents','units']].copy()
    tab[['EVR','TVR']]=tab[['EVR','TVR']].round(2)
    tab[['residents','units']]=tab[['residents','units']].astype(int)
    r=all_in_scope.EVR.corr(all_in_scope.TVR)
    r_text=f'{r:.5f}' if r==r else 'N/A'
    kpis=[card('Counties in selected geography',f'{len(all_in_scope):,}'),card('High dual vulnerability counties',f'{int(all_in_scope.dual.sum()):,}'),card('Pearson r (all counties in geography)',r_text),card('Visible counties after filtering',f'{len(visible):,}')]
    note=f'{state or "United States"} | National thresholds: EVR ≥ {Q["EVR"]:.2f}% · TVR ≥ {Q["TVR"]:.2f}%'
    return map_figure(S,metric,state),ranking_figure(S,metric,state),scatter_figure(visible,Q),None,tab.to_dict('records'),kpis,note

@app.callback(Output('county-detail','children'),Output('table','style_data_conditional'),Input('scatter','clickData'),Input('table','data'))
def county_detail(click,rows):
    styles=[{'if':{'row_index':'odd'},'backgroundColor':'#F6F8FA'}]
    if not click or not click.get('points'):return 'Select a county in the scatterplot to inspect its exact values.',styles
    cid=click['points'][0]['customdata'][0]
    if cid not in {r['id'] for r in (rows or [])}:return 'Select a county in the scatterplot to inspect its exact values.',styles
    a=X.loc[X.id==cid].iloc[0]
    # Row IDs stay stable when the table is sorted or filtered.
    import json
    styles.append({'if':{'filter_query':'{county} = '+json.dumps(a.county)+' && {state} = '+json.dumps(a.state)},'backgroundColor':'#FCE6D8','fontWeight':'bold'})
    return f'{a.county}, {a.state} | EVR {a.EVR:.2f}% ({a.residents:,.0f} residents) | TVR {a.TVR:.2f}% ({a.units:,.0f} housing units)',styles

if __name__ == '__main__':
    app.run(debug=False)
