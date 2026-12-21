"""Typed simulation-only configuration and finite accounting primitives."""
from dataclasses import asdict, dataclass
import hashlib
import json
import math

PROFILES=("terrestrial","remote","underwater","orbital","lunar","interplanetary")
FAULTS=("none","resource","crop","blackout","single","shared","maintenance")
TOLERANCE=1e-8


class Refused(ValueError):
    pass


@dataclass(frozen=True)
class Config:
    profile: str
    seed: int
    ticks: int
    severity: float
    fault: str

    def wire(self): return asdict(self)


def canonical(data):
    return json.dumps(data,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(",",":")).encode()


def digest(data):
    return hashlib.sha256(canonical(data)).hexdigest()


def admit(data):
    if type(data) is not dict or set(data)!={"profile","seed","ticks","severity","fault"}:
        raise Refused("Unknown or missing fields")
    profile,seed,ticks,severity,fault=(data[k] for k in ("profile","seed","ticks","severity","fault"))
    if type(profile) is not str or profile not in PROFILES or type(fault) is not str or fault not in FAULTS:
        raise Refused("Unknown profile or synthetic fault")
    if type(seed) is not int or not 0<=seed<2**32 or type(ticks) is not int or not 8<=ticks<=128:
        raise Refused("Invalid seed or tick budget")
    if type(severity) not in (int,float) or not 0<=severity<=1:
        raise Refused("Invalid dimensionless severity")
    return Config(profile,seed,ticks,float(severity),fault)


def witness(resource,initial,input,output,loss,final):
    vals=(initial,input,output,loss,final)
    if not all(type(x) in (int,float) and math.isfinite(x) and x>=0 for x in vals): raise Refused("Invalid stock or flow")
    delta=math.fsum([final,-initial,-input,output,loss])
    return dict(resource=resource,initial=initial,input=input,output=output,loss=loss,final=final,residual=delta)
