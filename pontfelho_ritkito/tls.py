"""HTTPS a hálózati szerverhez: tanúsítványok kezelése.

Két mód:
  * ``auto`` (alap): a program saját, helyi tanúsítványkiadót (CA) hoz létre, és azzal aláír egy
    szervertanúsítványt a gép összes helyi címére (IP-k, gépnév, gépnév.local, localhost).
    A klienseken egyszer telepíteni kell a CA-t (``ca.crt``) a „Megbízható legfelső szintű
    hitelesítésszolgáltatók” közé; utána a böngésző figyelmeztetés nélkül, lakattal nyitja meg az oldalt.
    A CA névkorlátozott (Name Constraints): csak a gép saját nevére, a gép saját /24-es alhálózatára
    (nem magánhálózati címnél pontosan a gép címére) és a 127.0.0.0/8-ra adhat ki érvényes tanúsítványt.
    Ha a kulcsa illetéktelen kézbe kerülne, akkor sem hamisíthatók vele külső (pl. banki) oldalak, sem a
    hálózat más részein lévő belső eszközök; a szerver saját alhálózatán IP-címmel elért eszközök igen –
    ezért a ca.key-t védeni kell (csak a felhasználó profiljában van).
  * ``own``: a cég saját tanúsítványa (PEM tanúsítvány + kulcs, pl. a céges CA-tól vagy az informatikától).

Ha a gép IP-címe megváltozik, vagy a szervertanúsítvány lejárat közelébe ér, indításkor automatikusan
újat készít ugyanazzal a CA-val – a klienseken nincs újabb teendő.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import ipaddress
import json
import socket
import ssl
from pathlib import Path
from .i18n import tr

CA_DAYS = 3650
SERVER_DAYS = 397          # Apple/Chrome szabály: legfeljebb ~13 hónapos szervertanúsítvány
RENEW_DAYS = 30
PRIVATE_NETS = ["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "127.0.0.0/8", "169.254.0.0/16"]


def tls_dir() -> Path:
    from .server import config_dir
    d = config_dir() / "tls"
    d.mkdir(parents=True, exist_ok=True)
    return d


def ca_cert_path() -> Path:
    return tls_dir() / "ca.crt"


def host_names() -> list[str]:
    """A gép DNS-nevei, amelyekre a szervertanúsítvány szól."""
    names = {"localhost"}
    h = socket.gethostname().strip()
    if h:
        names.update({h.lower(), h.lower() + ".local"})
    try:
        fq = socket.getfqdn().strip().lower()
        if fq and "." in fq and not fq.endswith(".arpa"):
            names.add(fq)
    except OSError:
        pass
    return sorted(names)


def server_ips(bind: str = "0.0.0.0") -> list[str]:
    from .server import local_addresses
    ips = set(local_addresses()) | {"127.0.0.1"}
    if bind and bind != "0.0.0.0":
        ips.add(bind)
    return sorted(ips, key=lambda a: tuple(int(x) for x in a.split(".")))


def fingerprint(pem_path: Path) -> str:
    """SHA-256 ujjlenyomat (így ellenőrizhető a kliensen, hogy valóban ezt a CA-t telepítették)."""
    der = ssl.PEM_cert_to_DER_cert(pem_path.read_text(encoding="ascii"))
    h = hashlib.sha256(der).hexdigest().upper()
    return ":".join(h[i:i + 2] for i in range(0, len(h), 2))


# ---------------------------------------------------------------------------- tanúsítványkészítés
def _now():
    return dt.datetime.now(dt.timezone.utc)


def _write_key(path: Path, key) -> None:
    from cryptography.hazmat.primitives import serialization
    path.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                       serialization.NoEncryption()))


def _write_cert(path: Path, cert) -> None:
    from cryptography.hazmat.primitives import serialization
    path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))


def ca_permitted_nets(ips: list[str]) -> list:
    """A CA által aláírható IP-tartományok: a gép magánhálózati címeinek /24-es alhálózata, a nem
    magánhálózati címek pontosan (/32), valamint a 127.0.0.0/8. (Korábban a teljes magánhálózati
    tartomány volt – az túl tág: a kulccsal a teljes belső hálózat IP-vel elért eszközei hamisíthatók lettek volna.)"""
    nets = {ipaddress.ip_network("127.0.0.0/8")}
    for i in ips:
        if ipaddress.ip_address(i).is_loopback:
            continue
        nets.add(ipaddress.ip_network(f"{i}/24", strict=False) if _is_private(i) else ipaddress.ip_network(f"{i}/32"))
    return sorted(nets, key=lambda n: (int(n.network_address), n.prefixlen))


def _is_private(ip: str) -> bool:
    a = ipaddress.ip_address(ip)
    return any(a in ipaddress.ip_network(n) for n in PRIVATE_NETS)


def _make_ca(d: Path, bind: str = "0.0.0.0"):
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID

    key = ec.generate_private_key(ec.SECP256R1())
    host = socket.gethostname() or "szerver"
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, f"Point Cloud Hoster helyi CA ({host})"),
                      x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Point Cloud Hoster")])
    permitted = [x509.IPAddress(n) for n in ca_permitted_nets(server_ips(bind))]
    permitted += [x509.DNSName(n) for n in host_names()]
    ski = x509.SubjectKeyIdentifier.from_public_key(key.public_key())
    cert = (x509.CertificateBuilder()
            .subject_name(name).issuer_name(name)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(_now() - dt.timedelta(days=1))
            .not_valid_after(_now() + dt.timedelta(days=CA_DAYS))
            .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
            .add_extension(x509.KeyUsage(digital_signature=True, key_cert_sign=True, crl_sign=True,
                                         content_commitment=False, key_encipherment=False,
                                         data_encipherment=False, key_agreement=False,
                                         encipher_only=False, decipher_only=False), critical=True)
            .add_extension(x509.NameConstraints(permitted_subtrees=permitted, excluded_subtrees=None),
                           critical=True)
            .add_extension(ski, critical=False)
            .sign(key, hashes.SHA256()))
    _write_key(d / "ca.key", key)
    _write_cert(d / "ca.crt", cert)
    (d / "server.crt").unlink(missing_ok=True)     # az új CA-val újra kell aláírni


def _load_ca(d: Path):
    from cryptography import x509
    from cryptography.hazmat.primitives import serialization
    cert = x509.load_pem_x509_certificate((d / "ca.crt").read_bytes())
    key = serialization.load_pem_private_key((d / "ca.key").read_bytes(), password=None)
    return cert, key


def _ca_covers(ca_cert, names: list[str]) -> bool:
    """Az aktuális gépnév(ek) benne vannak-e a CA névkorlátozásában (pl. átnevezett gép)."""
    from cryptography import x509
    try:
        nc = ca_cert.extensions.get_extension_for_class(x509.NameConstraints).value
    except x509.ExtensionNotFound:
        return True
    allowed = {n.value.lower() for n in nc.permitted_subtrees or [] if isinstance(n, x509.DNSName)}
    return all(n in allowed for n in names)


def ca_ip_nets(ca_cert) -> list:
    from cryptography import x509
    try:
        nc = ca_cert.extensions.get_extension_for_class(x509.NameConstraints).value
    except x509.ExtensionNotFound:
        return [ipaddress.ip_network("0.0.0.0/0")]
    return [n.value for n in nc.permitted_subtrees or [] if isinstance(n, x509.IPAddress)]


def uncovered_ips(bind: str = "0.0.0.0") -> list[str]:
    """A gép azon címei, amelyekre a mostani CA nem adhat ki tanúsítványt (új CA kellene hozzájuk)."""
    if not (tls_dir() / "ca.crt").exists():
        return []
    from cryptography import x509
    nets = ca_ip_nets(x509.load_pem_x509_certificate((tls_dir() / "ca.crt").read_bytes()))
    return [i for i in server_ips(bind) if not any(ipaddress.ip_address(i) in n for n in nets)]


def ca_is_broad() -> bool:
    """Régebbi (1.10.0 előtti) CA: a teljes magánhálózati tartományra érvényes – javasolt újat készíteni."""
    if not (tls_dir() / "ca.crt").exists():
        return False
    from cryptography import x509
    nets = ca_ip_nets(x509.load_pem_x509_certificate((tls_dir() / "ca.crt").read_bytes()))
    return any(n.prefixlen < 24 and not n.network_address.is_loopback for n in nets)


def new_ca(bind: str = "0.0.0.0") -> None:
    """Új tanúsítványkiadó (a klienseken újra telepíteni kell)."""
    _make_ca(tls_dir(), bind)
    ensure_auto_certs(bind)


def _make_server(d: Path, ips: list[str], names: list[str]) -> None:
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

    ca_cert, ca_key = _load_ca(d)
    nets = ca_ip_nets(ca_cert)
    ips = [i for i in ips if any(ipaddress.ip_address(i) in n for n in nets)]   # a CA-n kívülit kihagyjuk
    key = ec.generate_private_key(ec.SECP256R1())
    san = [x509.DNSName(n) for n in names] + [x509.IPAddress(ipaddress.ip_address(i)) for i in ips]
    cert = (x509.CertificateBuilder()
            .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, names[0] if names else ips[0])]))
            .issuer_name(ca_cert.subject)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(_now() - dt.timedelta(days=1))
            .not_valid_after(_now() + dt.timedelta(days=SERVER_DAYS))
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
            .add_extension(x509.KeyUsage(digital_signature=True, key_encipherment=False, content_commitment=False,
                                         data_encipherment=False, key_agreement=False, key_cert_sign=False,
                                         crl_sign=False, encipher_only=False, decipher_only=False), critical=True)
            .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
            .add_extension(x509.SubjectAlternativeName(san), critical=False)
            .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False)
            .sign(ca_key, hashes.SHA256()))
    _write_key(d / "server.key", key)
    # a lánc: szerver + CA (a kliens így akkor is felépíti, ha csak a CA van telepítve)
    _write_cert(d / "server.crt", cert)
    with open(d / "server.crt", "ab") as f:
        f.write((d / "ca.crt").read_bytes())
    (d / "server.json").write_text(json.dumps({"ips": ips, "names": names}), encoding="utf-8")


def _server_ok(d: Path, ips: list[str], names: list[str]) -> bool:
    from cryptography import x509
    try:
        meta = json.loads((d / "server.json").read_text(encoding="utf-8"))
        cert = x509.load_pem_x509_certificate((d / "server.crt").read_bytes())
    except (OSError, ValueError):
        return False
    if not set(ips) <= set(meta.get("ips", [])) or not set(names) <= set(meta.get("names", [])):
        return False
    return cert.not_valid_after_utc - _now() > dt.timedelta(days=RENEW_DAYS)


def ensure_auto_certs(bind: str = "0.0.0.0") -> tuple[Path, Path]:
    """A helyi CA és a szervertanúsítvány megléte (szükség esetén elkészíti). (tanúsítvány, kulcs)"""
    d = tls_dir()
    names = host_names()
    if not (d / "ca.crt").exists() or not (d / "ca.key").exists():
        _make_ca(d, bind)
    else:
        ca_cert, _ = _load_ca(d)
        if not _ca_covers(ca_cert, names) or ca_cert.not_valid_after_utc - _now() < dt.timedelta(days=SERVER_DAYS):
            _make_ca(d, bind)     # átnevezett gép vagy lejáró CA: új CA kell (a klienseken újra telepíteni)
    nets = ca_ip_nets(_load_ca(d)[0])
    ips = [i for i in server_ips(bind) if any(ipaddress.ip_address(i) in n for n in nets)]
    if not _server_ok(d, ips, names):
        _make_server(d, ips, names)
    return d / "server.crt", d / "server.key"


def server_context(cfg: dict) -> ssl.SSLContext:
    """A szerver TLS-környezete a beállítások szerint (hibánál magyar üzenetű RuntimeError)."""
    if cfg.get("tls_mode") == "own":
        cert, key = cfg.get("tls_cert") or "", cfg.get("tls_key") or ""
        if not cert or not Path(cert).is_file():
            raise RuntimeError(tr("HTTPS: nem található a megadott tanúsítványfájl."))
        if key and not Path(key).is_file():
            raise RuntimeError(tr("HTTPS: nem található a megadott kulcsfájl."))
    else:
        c, k = ensure_auto_certs(cfg.get("bind") or "0.0.0.0")
        cert, key = str(c), str(k)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    try:
        ctx.load_cert_chain(cert, key or None)
    except (ssl.SSLError, OSError) as ex:
        raise RuntimeError(tr('HTTPS: a tanúsítvány vagy a kulcs nem tölthető be ({0}).').format(ex)) from ex
    return ctx
