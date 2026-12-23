import json
import time

import zenoh

from parser import parse_openice

ZENOH_FOG_ROUTER = "tcp/127.0.0.1:7447"
ALLOWED_PARTICIPANTS = {
    "Numeric",
    "SampleArray",
    "HeartBeat",
    "DeviceIdentity",
    "PatientAlert",
}
CLOUD_KEY = "fog/bundle"
BUNDLE_INTERVAL_SEC = 3

bundle = {}


def on_sample(sample):
    key = str(sample.key_expr)
    if not key.startswith("domain") or "/" not in key:
        return

    domain, topic = key.split("/", 1)
    if topic not in ALLOWED_PARTICIPANTS:
        return

    parsed = parse_openice(topic, bytes(sample.payload))
    udi = parsed.get("unique_device_identifier")

    # (Opcional) filtrar solo los 3 participants/dispositivos que te interesan:
    # if udi not in ALLOWED_UDIS:
    #     return

    bundle.setdefault(domain, {}).setdefault(topic, {})
    subkey = parsed.get("metric_id") or udi or "latest"
    bundle[domain][topic][subkey] = parsed

    print(f"[LOG] {domain} | {topic} -> {parsed}")


def main():
    conf = zenoh.Config.from_json5(
        f'{{"mode":"client","connect":{{"endpoints":["{ZENOH_FOG_ROUTER}"]}}}}'
    )

    with zenoh.open(conf) as session:
        # 1. Suscriptor local para leer todos los domains desde zenohd
        sub = session.declare_subscriber("**", on_sample)
        # 2. Publicador hacia la clave que consumirá el Cloud
        pub = session.declare_publisher(CLOUD_KEY)

        print(
            f"Escuchando domain*/** | Publicando bundle en '{CLOUD_KEY}' cada {BUNDLE_INTERVAL_SEC}s..."
        )

        try:
            while True:
                time.sleep(BUNDLE_INTERVAL_SEC)
                if not bundle:
                    continue

                payload = json.dumps(bundle, ensure_ascii=False)
                pub.put(payload)
                print(f"[CLOUD -> {CLOUD_KEY}] {payload}\n" + "-" * 40)
        except KeyboardInterrupt:
            print("Deteniendo...")
        finally:
            sub.undeclare()


if __name__ == "__main__":
    main()
