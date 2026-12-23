import hashlib, json, random, socket, struct, threading, time

BROKERS = [("broker.emqx.io", 1883), ("hivemq.com", 1883)]

def _enc_len(n):
    out = bytearray()
    while True:
        b = n % 128; n //= 128
        out.append(b | (0x80 if n > 0 else 0))
        if n == 0: return bytes(out)

def _utf(s):
    b = s.encode("utf-8")
    return struct.pack("!H", len(b)) + b

class TeremRoom:
    def __init__(self, room_name, side, on_state, on_status):
        self.room = room_name.strip()
        self.side = side  # 1 = Велес, 2 = Макошь
        self.on_state = on_state
        self.on_status = on_status
        self.cid = f"veles_{random.randint(100000, 999999)}"
        h = hashlib.sha256(self.room.lower().encode("utf-8")).hexdigest()[:16]
        self.topic = f"veles_senet/terem/{h}"
        self.sock = None
        self.alive = True
        self.lock = threading.Lock()
        threading.Thread(target=self._loop, daemon=True).start()

    def close(self):
        self.alive = False
        with self.lock:
            if self.sock:
                try: self.sock.close()
                except Exception: pass
                self.sock = None

    def send_state(self, state_dict):
        if not self.alive: return
        payload = json.dumps({"sender": self.cid, "side": self.side, "st": state_dict}, ensure_ascii=False).encode("utf-8")
        var = _utf(self.topic) + payload
        pkt = b"\x31" + _enc_len(len(var)) + var  # PUBLISH retain=1, qos=0
        with self.lock:
            if self.sock:
                try: self.sock.sendall(pkt)
                except Exception: pass

    def _connect_once(self, host, port):
        s = socket.create_connection((host, port), timeout=6)
        s.settimeout(25)
        vh = _utf("MQTT") + b"\x04\x02" + struct.pack("!H", 30)
        pl = _utf(self.cid)
        s.sendall(b"\x10" + _enc_len(len(vh) + len(pl)) + vh + pl)
        if s.recv(4)[:2] != b"\x20\x02": raise RuntimeError("CONNACK fail")
        sub = struct.pack("!H", 1) + _utf(self.topic) + b"\x00"
        s.sendall(b"\x82" + _enc_len(len(sub)) + sub)
        return s

    def _loop(self):
        idx = 0
        while self.alive:
            host, port = BROKERS[idx % len(BROKERS)]; idx += 1
            try:
                s = self._connect_once(host, port)
                with self.lock: self.sock = s
                self.on_status(f"Терем «{self.room}»: в сети ({'Ψ Велес' if self.side==1 else '✡ Макошь'})")
                last_ping = time.time()
                while self.alive:
                    if time.time() - last_ping > 18:
                        s.sendall(b"\xc0\x00"); last_ping = time.time()
                    hdr = s.recv(1)
                    if not hdr: break
                    mult, rem = 1, 0
                    while True:
                        b = ord(s.recv(1)); rem += (b & 127) * mult; mult *= 128
                        if not (b & 128): break
                    body = b""
                    while len(body) < rem:
                        chunk = s.recv(rem - len(body))
                        if not chunk: break
                        body += chunk
                    if (hdr[0] >> 4) == 3 and len(body) > 2:
                        tlen = struct.unpack("!H", body[:2])[0]
                        raw = body[2 + tlen:].decode("utf-8", "ignore")
                        data = json.loads(raw)
                        if data.get("sender") != self.cid and "st" in data:
                            self.on_state(data["st"], data.get("side", 0))
            except Exception:
                if self.alive:
                    self.on_status(f"Терем «{self.room}»: переподключение...")
                    time.sleep(2.5)
