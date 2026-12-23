import struct


def _read_str(buf: bytes) -> str:
    return buf.rstrip(b"\x00").decode("utf-8", errors="ignore")


def _parse_time(buf: bytes) -> dict | None:
    if len(buf) < 8:
        return None
    # Time_t es @final: long sec; long nanosec;
    sec, nanosec = struct.unpack_from("<ii", buf, 0)
    return {"sec": sec, "nanosec": nanosec}


def _parse_emheader_fields(raw: bytes) -> dict[int, bytes]:
    fields: dict[int, bytes] = {}
    if len(raw) < 8:
        return fields
    pos = 8
    while pos + 4 <= len(raw):
        (emhdr,) = struct.unpack_from("<I", raw, pos)
        pos += 4
        lc = (emhdr >> 28) & 0x7
        member_id = emhdr & 0x0FFFFFFF

        if lc == 0:
            size = 1
        elif lc == 1:
            size = 2
        elif lc == 2:
            size = 4
        elif lc == 3:
            size = 8
        elif lc in (4, 5, 6, 7):
            if pos + 4 > len(raw):
                break
            (next_int,) = struct.unpack_from("<I", raw, pos)
            pos += 4
            if lc == 4 or lc == 5:
                size = next_int
            elif lc == 6:
                size = next_int * 4  # sequence<float>: N elementos de 4 bytes
            elif lc == 7:
                size = next_int * 8
        else:
            break

        fields[member_id] = raw[pos : pos + size]
        pos += size
        pos = (pos + 3) & ~3
    return fields


def parse_openice(topic: str, raw: bytes) -> dict:
    f = _parse_emheader_fields(raw)
    if not f:
        return {"raw_hex": raw.hex()}

    if topic == "HeartBeat":
        return {
            "unique_device_identifier": _read_str(f[0]) if 0 in f else None,
            "type": _read_str(f[1]) if 1 in f else None,
        }

    if topic in ("PatientAlert", "TechnicalAlert"):
        return {
            "unique_device_identifier": _read_str(f[0]) if 0 in f else None,
            "identifier": _read_str(f[1]) if 1 in f else None,
            "text": _read_str(f[2]) if 2 in f else None,
        }

    if topic == "Numeric":
        return {
            "unique_device_identifier": _read_str(f[0]) if 0 in f else None,
            "metric_id": _read_str(f[1]) if 1 in f else None,
            "vendor_metric_id": _read_str(f[2]) if 2 in f else "",
            "instance_id": struct.unpack_from("<i", f[3], 0)[0]
            if 3 in f and len(f[3]) >= 4
            else 0,
            "unit_id": _read_str(f[4]) if 4 in f else "",
            "value": round(struct.unpack_from("<f", f[5], 0)[0], 3)
            if 5 in f and len(f[5]) >= 4
            else None,
            "device_time": _parse_time(f[6]) if 6 in f else None,
            "presentation_time": _parse_time(f[7]) if 7 in f else None,
        }

    if topic == "SampleArray":
        values: list[float] = []
        if 6 in f and len(f[6]) >= 4:
            (count,) = struct.unpack_from("<I", f[6], 0)
            if len(f[6]) >= 4 + count * 4:
                values = [
                    round(v, 3) for v in struct.unpack_from(f"<{count}f", f[6], 4)
                ]
        return {
            "unique_device_identifier": _read_str(f[0]) if 0 in f else None,
            "metric_id": _read_str(f[1]) if 1 in f else None,
            "vendor_metric_id": _read_str(f[2]) if 2 in f else "",
            "instance_id": struct.unpack_from("<i", f[3], 0)[0]
            if 3 in f and len(f[3]) >= 4
            else 0,
            "unit_id": _read_str(f[4]) if 4 in f else "",
            "frequency": struct.unpack_from("<i", f[5], 0)[0]
            if 5 in f and len(f[5]) >= 4
            else 0,
            "values": values,
            "device_time": _parse_time(f[7]) if 7 in f else None,
            "presentation_time": _parse_time(f[8]) if 8 in f else None,
        }

    return {"raw_hex": raw.hex()}
