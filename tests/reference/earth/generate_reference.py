"""Independent references: author COV-OBS reader, SciPy QR, analytic SIFM/static.
No GTDataLoader import is permitted. Numerical tolerances precede production.
"""
import sys,json,hashlib,warnings,importlib.metadata
from pathlib import Path
import numpy as np
from scipy.interpolate import make_lsq_spline
with warnings.catch_warnings(record=True) as imported:
 warnings.simplefilter('always');import chaosmagpy as cp
assert 'gtdataloader' not in sys.modules
assert all(w.category is DeprecationWarning and 'chararray class is deprecated' in str(w.message) and 'hdf5storage' in w.filename for w in imported)
import argparse
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--input',type=Path,default=Path(__file__).resolve().parent)
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args();W=args.input.resolve();OUT=args.output.resolve();OUT.mkdir(parents=True,exist_ok=False)
identities=json.loads((W/'source-identities.json').read_text(encoding='utf-8'))
for name in ['MCO_CM6.shc','MLI_CM6.shc','COV-OBS.x2-int','COV-OBS.x2-int.shc','LCS-1.shc','SIFM.shc']:
 body=(W/name).read_bytes();assert len(body)==identities[name]['size'] and hashlib.sha256(body).hexdigest()==identities[name]['sha256']

TOL_COEF=2e-4;TOL_FIELD=.01
def read(name):
 lines=[x for x in (W/name).read_text(encoding='utf-8').splitlines() if x.strip() and not x.lstrip().startswith('#')]
 h=np.fromstring(lines[0],sep=' ',dtype=int);t=np.fromstring(lines[1],sep=' ');v=np.loadtxt(lines[2:]);return h,t,v[:,2:].T
h,t,y=read('MCO_CM6.shc');breaks=np.linspace(1999,2019.5,42);knots=np.r_[np.repeat(breaks[0],4),breaks,np.repeat(breaks[-1],4)]
cm=make_lsq_spline(t,y,knots,k=4,method='qr')
assert np.max(abs(cm(t)-y))<1e-4
# Independent interval quartic check using all six printed sites per half-year.
local_error=0.
for i in range(41):
 x=t[5*i:5*i+6];v=y[5*i:5*i+6];c=np.polynomial.polynomial.polyfit(x-x[0],v,4);test=np.linspace(x[0],x[-1],17)
 vv=np.polynomial.polynomial.polyval(test-x[0],c).T
 local_error=max(local_error,float(np.max(abs(vv-cm(test)))))
assert local_error<TOL_COEF,local_error
cov=cp.load_CovObs_txtfile(str(W/'COV-OBS.x2-int'))
hc,tc,yc=read('COV-OBS.x2-int.shc');mjd=cp.data_utils.dyear_to_mjd(tc,leap_year=True)
valid=(mjd>=cov.breaks[0])&(mjd<=cov.breaks[-1])
cv=cov.synth_coeffs(mjd[valid]);shc_delta=float(np.max(abs(cv-yc[valid])))
# Printed four-decimal calendar years introduce time rounding; this SHC is
# diagnostic only, never used instead of the original author B-splines.
hs,ts,ys=read('SIFM.shc');assert np.array_equal(ys[0,195:],ys[1,195:])
_,_,ml=read('MLI_CM6.shc');_,_,lc=read('LCS-1.shc')
models={
 1:(1,18,t,lambda d:cm(d),'CM6 published order-4 SV / integrated order-5 MF, half-year knots; independent SciPy QR'),
 2:(14,120,np.array([2015.]),lambda d:np.repeat(ml[:1],len(d),axis=0),'author static SHC'),
 3:(1,14,np.arange(1840.,2020.1,2),lambda d:cov.synth_coeffs((d-2000)*365.25),'author ChaosMagPy load_CovObs_txtfile / original B-splines'),
 4:(1,185,np.array([2015.0007]),lambda d:np.repeat(lc[:1],len(d),axis=0),'author static SHC, all degrees'),
 5:(1,13,ts,lambda d:ys[0,:195]+(d[:,None]-ts[0])/(ts[1]-ts[0])*(ys[1,:195]-ys[0,:195]),'analytic linear SV from both author snapshots'),
 6:(14,70,np.array([ts[0]]),lambda d:np.repeat(ys[:1,195:],len(d),axis=0),'both author snapshots, identical high degrees'),
}
report={'coefficient_atol_nt':TOL_COEF,'field_atol_nt':TOL_FIELD,'cm6_all_samples_fit_max_nt':float(np.max(abs(cm(t)-y))),'cm6_independent_interval_polynomials_max_nt':local_error,'cov_calendar_shc_vs_original_max_nt':shc_delta,'versions':{n:importlib.metadata.version(n) for n in ['numpy','scipy','chaosmagpy']},'expected_import_notifications':[{'category':w.category.__name__,'message':str(w.message)} for w in imported],'products':[]}
rng=np.random.default_rng(20261206);r,th,ph=np.meshgrid([6371.2,6771.2,8000.],[0.,15.,90.,180.],[-150.,45.],indexing='ij');coords=np.c_[r.ravel(),th.ravel(),ph.ravel()]
for code,(lo,hi,base,fn,method) in models.items():
 dates=np.unique(np.r_[base,rng.uniform(base[0],base[-1],64),(base[:-1]+base[1:])/2]) if len(base)>1 else base
 coeff=fn(dates);field_dates=dates[np.linspace(0,len(dates)-1,min(8,len(dates)),dtype=int)];field_coeff=fn(field_dates);fields=[]
 with warnings.catch_warnings(record=True) as poles:
  warnings.simplefilter('always')
  for c in field_coeff:
   b=np.array(cp.model_utils.synth_values(c,coords[:,0],coords[:,1],coords[:,2],nmin=lo,nmax=hi)).T
   if lo>1:
    padded=np.r_[np.zeros(lo**2-1),c];bp=np.array(cp.model_utils.synth_values(padded,coords[:,0],coords[:,1],coords[:,2],nmin=1,nmax=hi)).T
    assert np.max(abs(b-bp))<1e-10
   fields.append(b)
 assert all(w.category is UserWarning and str(w.message)=='Input coordinates include the poles.' for w in poles)
 assert np.all(np.isfinite(coeff)) and np.all(np.isfinite(fields))
 path=OUT/f'profile-{code}.npz';np.savez_compressed(path,dates=dates,coefficients=coeff,field_dates=field_dates,field_coefficients=field_coeff,coordinates=coords,fields=np.array(fields))
 report['products'].append(dict(profile=code,degree_range=[lo,hi],method=method,dates=len(dates),coefficients=coeff.size,field_points=len(field_dates)*len(coords),pole_notifications=len(poles),sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
(OUT/'reference.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report),flush=True)
