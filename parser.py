from dataclasses import dataclass, field

from pycdr2 import IdlStruct
from pycdr2.types import float32, int32, sequence, uint32


@dataclass
class Time(IdlStruct, typename="ice::Time_t"):
    sec: int32
    nanosec: uint32


@dataclass
class HeartBeat(IdlStruct, typename="ice::HeartBeat"):
    unique_device_identifier: str
    type: str


@dataclass
class PatientAlert(IdlStruct, typename="ice::Alert"):
    unique_device_identifier: str
    identifier: str
    text: str


@dataclass
class Numeric(IdlStruct, typename="ice::Numeric"):
    unique_device_identifier: str
    metric_id: str
    vendor_metric_id: str = ""
    instance_id: int32 = 0
    unit_id: str = ""
    value: float32 = 0.0
    device_time: Time = field(default_factory=lambda: Time(0, 0))
    presentation_time: Time = field(default_factory=lambda: Time(0, 0))


@dataclass
class SampleArray(IdlStruct, typename="ice::SampleArray"):
    unique_device_identifier: str
    metric_id: str
    vendor_metric_id: str = ""
    instance_id: int32 = 0
    unit_id: str = ""
    frequency: int32 = 0
    values: sequence[float32] = field(default_factory=list)
    device_time: Time = field(default_factory=lambda: Time(0, 0))
    presentation_time: Time = field(default_factory=lambda: Time(0, 0))


TOPIC_MODELS = {
    "HeartBeat": HeartBeat,
    "PatientAlert": PatientAlert,
    "Numeric": Numeric,
    "SampleArray": SampleArray,
}


def parse_openice(topic: str, raw: bytes) -> dict:
    model = TOPIC_MODELS.get(topic)
    if not model:
        return {"raw_hex": raw.hex()}
    obj = model.deserialize(raw)
    return {
        k: ({"sec": v.sec, "nanosec": v.nanosec} if isinstance(v, Time) else v)
        for k, v in obj.__dict__.items()
    }
