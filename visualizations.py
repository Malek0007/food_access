import json
from pathlib import Path

import plotly.graph_objects as go

BLUE='#246B9B'; ORANGE='#C65D22'; GRAY='#7790A3'; INK='#17324D'
LABEL={'EVR':'Economic Vulnerability Rate (EVR)','TVR':'Transportation Vulnerability Rate (TVR)'}


def _decode_topology(topology, object_name='subunits'):
    """Decode the bundled TopoJSON state boundaries into a GeoJSON collection."""
    transform = topology['transform']
    scale, translate = transform['scale'], transform['translate']
    decoded_arcs = []
    for arc in topology['arcs']:
        x = y = 0
        points = []
        for dx, dy in arc:
            x += dx
            y += dy
            points.append([x * scale[0] + translate[0], y * scale[1] + translate[1]])
        decoded_arcs.append(points)

    def join_arcs(indices):
        points = []
        for index in indices:
            arc = decoded_arcs[index if index >= 0 else ~index]
            if index < 0:
                arc = list(reversed(arc))
            points.extend(arc if not points else arc[1:])
        return points

    def decode_geometry(geometry):
        kind, coordinates = geometry['type'], geometry['arcs']
        if kind == 'Polygon':
            coordinates = [join_arcs(ring) for ring in coordinates]
        elif kind == 'MultiPolygon':
            coordinates = [[join_arcs(ring) for ring in polygon] for polygon in coordinates]
        else:
            raise ValueError(f'Unsupported state boundary geometry: {kind}')
        return {'type': kind, 'coordinates': coordinates}

    geometries = topology['objects'][object_name]['geometries']
    return {
        'type': 'FeatureCollection',
        'features': [
            {
                'type': 'Feature',
                'id': geometry['id'],
                'properties': geometry.get('properties', {}),
                'geometry': decode_geometry(geometry),
            }
            for geometry in geometries
        ],
    }


_TOPOLOGY_PATH = Path(__file__).resolve().parent / 'assets' / 'usa_110m.json'
with _TOPOLOGY_PATH.open(encoding='utf-8') as _topology_file:
    STATE_GEOJSON = _decode_topology(json.load(_topology_file))

def base(fig, height=340):
    fig.update_layout(template='plotly_white',height=height,font=dict(family='Arial, sans-serif',color=INK,size=12),margin=dict(l=20,r=20,t=20,b=30),paper_bgcolor='white',plot_bgcolor='white',clickmode='event+select')
    return fig

def map_figure(s, metric='EVR', selected=None):
    fig=go.Figure(go.Choropleth(
        locations=s.code,
        locationmode='geojson-id',
        geojson=STATE_GEOJSON,
        featureidkey='id',
        z=s[metric],
        zmin=0,
        zmax=float(s[metric].max()),
        colorscale='Blues',
        customdata=s[['state','EVR','TVR']].to_numpy(),
        marker_line_color='white',
        marker_line_width=.8,
        colorbar=dict(title='Rate (%)',len=.75),
        hovertemplate='%{customdata[0]}<br>EVR: %{customdata[1]:.2f}%<br>TVR: %{customdata[2]:.2f}%<extra></extra>'
    ))
    if selected:
        a=s[s.state==selected]
        fig.add_trace(go.Choropleth(
            locations=a.code,
            locationmode='geojson-id',
            geojson=STATE_GEOJSON,
            featureidkey='id',
            z=a[metric],
            zmin=0,
            zmax=float(s[metric].max()),
            colorscale='Blues',
            showscale=False,
            marker_line_color=ORANGE,
            marker_line_width=3,
            customdata=a[['state','EVR','TVR']].to_numpy(),
            hovertemplate='%{customdata[0]}<br>EVR: %{customdata[1]:.2f}%<br>TVR: %{customdata[2]:.2f}%<extra></extra>'
        ))
    # The supplied GeoJSON is embedded in each trace. No basemap or remote
    # TopoJSON request is needed to draw or interact with the state shapes.
    fig.update_geos(scope='usa',projection_type='albers usa',bgcolor='white',showland=False,showcoastlines=False,showcountries=False,showlakes=False)
    base(fig,360)
    fig.update_layout(margin=dict(l=0,r=0,t=5,b=5),uirevision='food-access-state-map')
    return fig

def ranking_figure(s, metric='EVR', selected=None):
    a=s.sort_values(metric,ascending=True)
    fig=go.Figure(go.Bar(x=a[metric],y=a.state,orientation='h',marker_color=[ORANGE if v==selected else BLUE for v in a.state],customdata=a[['state','EVR','TVR']].to_numpy(),hovertemplate='%{customdata[0]}<br>EVR: %{customdata[1]:.2f}%<br>TVR: %{customdata[2]:.2f}%<extra></extra>'))
    # All 51 states and DC remain available: vertical zoom/scroll via modebar or panel.
    base(fig,1060);fig.update_layout(margin=dict(l=145,r=20,t=12,b=45),xaxis_title=LABEL[metric]+' (%)',yaxis=dict(tickfont=dict(size=11),automargin=True,categoryorder='array',categoryarray=a.state.tolist()),xaxis=dict(rangemode='tozero',fixedrange=True));return fig

def scatter_figure(x,q,context='United States'):
    fig=go.Figure()
    for dual,name,color in [(False,'Other counties',GRAY),(True,'High dual vulnerability',ORANGE)]:
        a=x[x.dual==dual]
        fig.add_trace(go.Scatter(x=a.EVR,y=a.TVR,mode='markers',name=name,marker=dict(color=color,size=7 if dual else 5,opacity=.72 if dual else .45),customdata=a[['id','county','state','residents','units']].to_numpy(),hovertemplate='%{customdata[1]}, %{customdata[2]}<br>EVR: %{x:.2f}%<br>TVR: %{y:.2f}%<br>Affected residents: %{customdata[3]:,.0f}<br>Affected housing units: %{customdata[4]:,.0f}<extra></extra>'))
    xmax=max(float(x.EVR.max())*1.06 if len(x) else 0,q['EVR']*1.13,1)
    ymax=max(float(x.TVR.max())*1.06 if len(x) else 0,q['TVR']*1.3,1)
    fig.add_shape(type='rect',x0=q['EVR'],x1=xmax,y0=q['TVR'],y1=ymax,fillcolor='rgba(198,93,34,0.08)',line_width=0,layer='below')
    fig.add_vline(x=q['EVR'],line_dash='dash',line_color='#6B7280')
    fig.add_hline(y=q['TVR'],line_dash='dash',line_color='#6B7280')
    base(fig,400);fig.update_layout(margin=dict(l=65,r=20,t=15,b=110),xaxis=dict(title='Economic Vulnerability Rate (%)',range=[0,xmax],zeroline=False),yaxis=dict(title='Transportation Vulnerability Rate (%)',range=[0,ymax],zeroline=False),legend=dict(orientation='h',x=0,xanchor='left',y=-.20,yanchor='top'))
    if x.empty: fig.add_annotation(text='No counties match the current filters',x=.5,y=.5,xref='paper',yref='paper',showarrow=False)
    return fig
