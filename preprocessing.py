from pathlib import Path
import pandas as pd

DATA = Path(__file__).resolve().parent / 'data' / 'food_access.csv'
STATES = dict(zip('Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Delaware|District of Columbia|Florida|Georgia|Hawaii|Idaho|Illinois|Indiana|Iowa|Kansas|Kentucky|Louisiana|Maine|Maryland|Massachusetts|Michigan|Minnesota|Mississippi|Missouri|Montana|Nebraska|Nevada|New Hampshire|New Jersey|New Mexico|New York|North Carolina|North Dakota|Ohio|Oklahoma|Oregon|Pennsylvania|Rhode Island|South Carolina|South Dakota|Tennessee|Texas|Utah|Vermont|Virginia|Washington|West Virginia|Wisconsin|Wyoming'.split('|'), 'AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY'.split()))

def prepare(path=DATA, distance='1 Mile'):
    raw=pd.read_csv(path)
    fields={'County':'county','State':'state','Population':'population','Housing Data.Total Housing Units':'housing',f'Low Access Numbers.Low Income People.{distance}':'residents',f'Vehicle Access.{distance}':'units'}
    x=raw[list(fields)].rename(columns=fields).copy()
    numeric=['population','housing','residents','units']
    x[numeric]=x[numeric].apply(pd.to_numeric,errors='raise')
    assert not x.isna().any().any(), 'Missing values in selected attributes'
    assert not x.duplicated(['state','county']).any(), 'Duplicate county keys'
    assert (x[['population','housing']]>0).all().all(), 'Invalid denominator'
    assert ((x.residents>=0)&(x.units>=0)&(x.residents<=x.population)&(x.units<=x.housing)).all(), 'Invalid affected counts'
    x['EVR']=100*x.residents/x.population
    x['TVR']=100*x.units/x.housing
    x['id']=x.state+' | '+x.county
    q=x[['EVR','TVR']].quantile(.75).to_dict()
    x['dual']=(x.EVR>=q['EVR'])&(x.TVR>=q['TVR'])
    s=x.groupby('state',as_index=False)[numeric].sum()
    s['EVR']=100*s.residents/s.population
    s['TVR']=100*s.units/s.housing
    s['code']=s.state.map(STATES)
    assert s.code.notna().all(), 'Missing state abbreviations'
    return x,s,q

def county_subset(x,state=None,dual_only=False):
    out=x if not state else x[x.state==state]
    return out[out.dual] if dual_only else out
