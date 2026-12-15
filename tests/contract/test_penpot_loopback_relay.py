"""Exercise the private loopback transport without running or qualifying Penpot."""

import copy
import importlib.util
import socket
import socketserver
import subprocess
import threading
from contextlib import contextmanager
from pathlib import Path

import pytest

pytestmark = pytest.mark.contract
ROOT = Path(__file__).resolve().parents[2]


def load_runner():
    spec = importlib.util.spec_from_file_location(
        "penpot_relay_runner", ROOT / "adapters/penpot/qualification/run_native.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def inspected_endpoint(runner):
    container_id = "c" * 64
    image_id = "sha256:" + "a" * 64
    network_id = "d" * 64
    name = runner.PROJECT + "_qualification"
    network = {
        "Id": network_id,
        "Name": name,
        "Driver": "bridge",
        "Internal": True,
        "IPAM": {"Config": [{"Subnet": "172.18.0.0/16", "Gateway": "172.18.0.1"}]},
        "Containers": {container_id: {"IPv4Address": "172.18.0.2/16"}},
    }
    container = {
        "Id": container_id,
        "Image": image_id,
        "State": {"Running": True},
        "Config": {
            "Labels": {
                "com.docker.compose.project": runner.PROJECT,
                "com.docker.compose.service": "penpot-frontend",
            }
        },
        "HostConfig": {"PortBindings": {"8080/tcp": [{"HostIp": "127.0.0.1", "HostPort": "9001"}]}},
        "NetworkSettings": {
            "Ports": {},
            "Networks": {name: {"NetworkID": network_id, "IPAddress": "172.18.0.2"}},
        },
    }
    return container, network, container_id, image_id


def test_relay_selected_only_when_exact_owned_frontend_has_no_effective_mapping():
    runner = load_runner()
    container, network, container_id, image_id = inspected_endpoint(runner)
    result = runner.select_loopback_transport(container, network, container_id, image_id)
    assert result["mode"] == "bounded-host-loopback-relay"
    assert result["target_host"] == "172.18.0.2"
    assert result["target_port"] == 8080
    assert result["listen_host"] == "127.0.0.1"
    assert result["listen_port"] == 9001
    container["NetworkSettings"]["Ports"] = copy.deepcopy(container["HostConfig"]["PortBindings"])
    result = runner.select_loopback_transport(container, network, container_id, image_id)
    assert result["mode"] == "docker-published-loopback"


@pytest.mark.parametrize(
    "change",
    [
        "container",
        "image",
        "project",
        "service",
        "stopped",
        "external",
        "network",
        "member",
        "address",
        "extra-network",
        "public-port",
    ],
)
def test_relay_refuses_wrong_ownership_or_target_even_with_private_ip(change):
    runner = load_runner()
    container, network, container_id, image_id = inspected_endpoint(runner)
    if change == "container":
        container["Id"] = "b" * 64
    elif change == "image":
        container["Image"] = "sha256:" + "b" * 64
    elif change in {"project", "service"}:
        container["Config"]["Labels"]["com.docker.compose." + change] = "another-owner"
    elif change == "stopped":
        container["State"]["Running"] = False
    elif change == "external":
        network["Internal"] = False
    elif change == "network":
        network["Id"] = "b" * 64
    elif change == "member":
        network["Containers"] = {"b" * 64: {"IPv4Address": "172.18.0.2/16"}}
    elif change == "address":
        network["Containers"][container_id]["IPv4Address"] = "172.18.0.3/16"
    elif change == "extra-network":
        container["NetworkSettings"]["Networks"]["external"] = {}
    else:
        container["NetworkSettings"]["Ports"] = {
            "8080/tcp": [{"HostIp": "0.0.0.0", "HostPort": "9001"}]
        }
    with pytest.raises(ValueError):
        runner.select_loopback_transport(container, network, container_id, image_id)


@contextmanager
def echo_server():
    entered = threading.Event()

    class Echo(socketserver.BaseRequestHandler):
        def handle(self):
            entered.set()
            self.request.settimeout(2)
            try:
                while data := self.request.recv(65536):
                    self.request.sendall(data)
            except (OSError, TimeoutError):
                pass

    with socketserver.ThreadingTCPServer(("127.0.0.1", 0), Echo) as server:
        thread = threading.Thread(
            target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True
        )
        thread.start()
        try:
            yield server.server_address[1], entered
        finally:
            server.shutdown()
            thread.join(timeout=2)


def test_relay_preserves_http_websocket_bytes_and_half_close_then_removes_listener():
    runner = load_runner()
    payload = b"GET /mcp/ws HTTP/1.1\r\nUpgrade: websocket\r\n\r\n\x81\x04\x00\xff\x01\x02"
    with echo_server() as (port, _):
        relay = runner.LoopbackRelay("127.0.0.1", target_port=port, listen_port=0)
        with relay:
            address = relay.server_address
            with socket.create_connection(address, timeout=2) as client:
                client.sendall(payload)
                client.shutdown(socket.SHUT_WR)
                received = b""
                while part := client.recv(65536):
                    received += part
            assert received == payload
        assert relay.snapshot()["shutdown_succeeded"] is True
        assert relay.snapshot()["active_connections"] == 0
        with pytest.raises(OSError):
            socket.create_connection(address, timeout=0.2)


def test_relay_bounds_concurrency_without_queueing_extra_worker_threads():
    runner = load_runner()
    with (
        echo_server() as (port, entered),
        runner.LoopbackRelay(
            "127.0.0.1", target_port=port, listen_port=0, maximum_connections=1
        ) as relay,
    ):
        with socket.create_connection(relay.server_address, timeout=2) as first:
            assert entered.wait(1)
            with socket.create_connection(relay.server_address, timeout=2) as second:
                assert second.recv(1) == b""
            first.sendall(b"ok")
            assert first.recv(2) == b"ok"
        assert relay.snapshot()["peak_connections"] == 1
        assert relay.snapshot()["connection_rejections"] == 1


def test_relay_rejects_transfer_above_declared_byte_budget():
    runner = load_runner()
    with (
        echo_server() as (port, _),
        runner.LoopbackRelay(
            "127.0.0.1", target_port=port, listen_port=0, maximum_forward_bytes=4
        ) as relay,
    ):
        with socket.create_connection(relay.server_address, timeout=2) as client:
            client.sendall(b"excess")
            assert client.recv(1) == b""
        assert relay.snapshot()["byte_limit_exceeded"] is True
        assert relay.snapshot()["reserved_forward_bytes"] <= 4


def test_idle_relay_connection_is_bounded():
    runner = load_runner()
    with (
        echo_server() as (port, _),
        runner.LoopbackRelay(
            "127.0.0.1", target_port=port, listen_port=0, idle_seconds=0.05
        ) as relay,
    ):
        with socket.create_connection(relay.server_address, timeout=2) as client:
            assert client.recv(1) == b""
        assert relay.snapshot()["idle_closes"] == 1


@pytest.mark.parametrize(
    "field", ["target_port", "listen_port", "maximum_connections", "maximum_forward_bytes"]
)
@pytest.mark.parametrize("value", [True, 1.5, float("nan"), float("inf"), "32"])
def test_integral_transport_budgets_refuse_non_integer_values(field, value):
    runner = load_runner()
    arguments = {"listen_port": 0, field: value}
    with pytest.raises(ValueError):
        relay = runner.LoopbackRelay("127.0.0.1", **arguments)
        relay.close()


@pytest.mark.parametrize("value", [True, float("nan"), float("inf"), "180"])
def test_idle_budget_refuses_boolean_nonfinite_or_non_numeric_values(value):
    runner = load_runner()
    with pytest.raises(ValueError):
        relay = runner.LoopbackRelay("127.0.0.1", listen_port=0, idle_seconds=value)
        relay.close()


def test_failed_container_teardown_cannot_leave_the_relay_listener_alive(monkeypatch):
    runner = load_runner()
    with echo_server() as (port, entered):
        relay = runner.LoopbackRelay("127.0.0.1", target_port=port, listen_port=0)
        with relay:
            address = relay.server_address
            with socket.create_connection(address, timeout=2):
                assert entered.wait(1)

                def fail_cleanup(command, *, timeout):
                    assert "down" in command
                    assert relay.snapshot()["shutdown_succeeded"] is True
                    return subprocess.CompletedProcess(command, 1, "", "controlled failure")

                monkeypatch.setattr(runner, "execute", fail_cleanup)
                report = {"application_qualified": True, "containers": []}
                runner.finalize_runtime(
                    report,
                    ["docker", "compose"],
                    [],
                    owns_project=True,
                    save_text=lambda name, text: None,
                    relay=relay,
                )
                assert report["application_qualified"] is False
                assert report["cleanup_succeeded"] is False
                assert report["loopback_transport"]["relay"]["shutdown_succeeded"] is True
            with pytest.raises(OSError):
                socket.create_connection(address, timeout=0.2)
