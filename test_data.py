from preprocessing import prepare,county_subset
from visualizations import map_figure,ranking_figure,scatter_figure
x,s,q=prepare()
assert len(x)==3142 and len(s)==51
assert x.dual.sum()==517
assert abs(x.EVR.corr(x.TVR)-.5491707061710106)<1e-10
assert len(county_subset(x,'Mississippi'))==82
assert county_subset(x,'Mississippi',True).dual.all()
assert len(map_figure(s).data[0].locations)==51
assert len(ranking_figure(s).data[0].x)==51
scatter=scatter_figure(x,q)
assert sum(len(t.x) for t in scatter.data)==3142
assert scatter.layout.height==400
assert scatter.layout.margin.b==110
assert scatter.layout.legend.orientation=='h'
assert scatter.layout.legend.y==-.2 and scatter.layout.legend.yanchor=='top'
assert len(map_figure(s,'TVR','Mississippi').data)==2
print('PASS: 3,142 counties, 51 jurisdictions, thresholds, filtering and chart construction')
print('National thresholds:',q)
print('High dual counties:',x.dual.sum())
print('Pearson r:',x.EVR.corr(x.TVR))
print('Top EVR:',s.nlargest(5,'EVR')[['state','EVR']].to_string(index=False))
print('Top TVR:',s.nlargest(5,'TVR')[['state','TVR']].to_string(index=False))
