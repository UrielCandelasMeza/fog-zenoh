import json
import time

import zenoh

ZENOH_FOG_ROUTER = "tcp/127.0.0.1:7447"
ALLOWED_PARTICIPANTS = {"part1", "part2", "part3"}
CLOUD_KEY = "fog/bundle"
BUNDLE_INTERVAL_SEC = 3

bundle = {}


def on_sample(sample):
    key = str(sample.key_expr)  # "domain10/rt/part1"
    if "/" not in key:
        return

    domain, topic = key.split("/", 1)

    # Filtro rápido: solo los 3 participants que te interesan
    if not any(p in topic for p in ALLOWED_PARTICIPANTS):
        return

    raw = bytes(sample.payload)
    try:
        value = raw.decode("utf-8", errors="ignore").strip("\x00")
    except Exception:
        value = raw.hex()

    bundle.setdefault(domain, {})[topic] = value

    # Log en consola de cada participant recibido
    print(f"[LOG] {domain} | {topic} -> {value}")


def main():
    conf = zenoh.Config.from_json5(
        f'{{"mode":"client","connect":{{"endpoints":["{ZENOH_FOG_ROUTER}"]}}}}'
    )

    with zenoh.open(conf) as session:
        # 1. Suscriptor local para leer todos los domains desde zenohd
        sub = session.declare_subscriber("domain*/**", on_sample)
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
