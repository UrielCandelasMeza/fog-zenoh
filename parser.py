from dataclasses import dataclass, field

from pycdr2 import IdlStruct
from pycdr2.decorator import mutable
from pycdr2.types import float32, int32, sequence, uint32


@dataclass
class Time(IdlStruct, typename="ice::Time_t"):
    sec: int32
    nanosec: uint32


@dataclass
@mutable
class HeartBeat(IdlStruct, typename="ice::HeartBeat"):
    unique_device_identifier: str = field(metadata={"id": 0})
    type: str = field(metadata={"id": 1})


@dataclass
@mutable
class PatientAlert(IdlStruct, typename="ice::Alert"):
    unique_device_identifier: str = field(metadata={"id": 0})
    identifier: str = field(metadata={"id": 1})
    text: str = field(metadata={"id": 2})


@dataclass
@mutable
class Numeric(IdlStruct, typename="ice::Numeric"):
    unique_device_identifier: str = field(metadata={"id": 0})
    metric_id: str = field(metadata={"id": 1})
    vendor_metric_id: str = field(default="", metadata={"id": 2})
    instance_id: int32 = field(default=0, metadata={"id": 3})
    unit_id: str = field(default="", metadata={"id": 4})
    value: float32 = field(default=0.0, metadata={"id": 5})
    device_time: Time = field(default_factory=lambda: Time(0, 0), metadata={"id": 6})
    presentation_time: Time = field(
        default_factory=lambda: Time(0, 0), metadata={"id": 7}
    )


@dataclass
@mutable
class SampleArray(IdlStruct, typename="ice::SampleArray"):
    unique_device_identifier: str = field(metadata={"id": 0})
    metric_id: str = field(metadata={"id": 1})
    vendor_metric_id: str = field(default="", metadata={"id": 2})
    instance_id: int32 = field(default=0, metadata={"id": 3})
    unit_id: str = field(default="", metadata={"id": 4})
    frequency: int32 = field(default=0, metadata={"id": 5})
    values: sequence[float32] = field(default_factory=list, metadata={"id": 6})
    device_time: Time = field(default_factory=lambda: Time(0, 0), metadata={"id": 7})
    presentation_time: Time = field(
        default_factory=lambda: Time(0, 0), metadata={"id": 8}
    )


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
