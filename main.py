import os
from dotenv import load_dotenv
import requests

load_dotenv()


class UbusClient:
    def __init__(self, url, username, password):
        self.url = url.rstrip("/")
        self.username = username
        self.password = password
        self.request_id = 1
        self.session = "00000000000000000000000000000000"

    def _next_id(self):
        rid = self.request_id
        self.request_id += 1
        return rid

    def _call(self, params):
        payload = {
            "jsonrpc": "2.0",
            "id": self._next_id(),
            "method": "call",
            "params": params,
        }

        resp = requests.post(
            f"{self.url}/ubus",
            json=payload,
            headers={
                "Content-Type": "application/json;charset=UTF-8",
                "Origin": self.url,
                "Referer": f"{self.url}/",
                "User-Agent": "Mozilla/5.0",
            },
            verify=False,
            timeout=10,
        )
        return resp.json()

    def login(self):
        resp = self._call([
            self.session,
            "session",
            "login",
            {
                "username": self.username,
                "password": self.password,
            }
        ])

        try:
            self.session = resp["result"][1]["ubus_rpc_session"]
            print(f"UBUS session: {self.session}")
            return True
        except Exception:
            print("Login failed:", resp)
            return False

    def get_blocking_list(self):
        resp = self._call([
            self.session,
            "data_repo.weboui",
            "parentctrl_get",
            {}
        ])

        try:
            return resp["result"][1]["blocking_list"]
        except Exception:
            print("Failed to read blocking list:", resp)
            return None

    def toggle_entry(self, entry):
        # REQUIRED by firmware
        entry["_method"] = "update"
        entry["enabled"] = not entry.get("enabled", False)

        print(f"Toggling entry {_safe(entry)}")

        return self._call([
            self.session,
            "data_repo.weboui",
            "parentctrl_set",
            {
                "blocking_list": [entry]
            }
        ])


def _safe(entry):
    """Prevent printing sensitive data by accident."""
    return {k: entry[k] for k in ("_idx", "mac", "enabled") if k in entry}


def main():
    print("Hello from network-block!")

    client = UbusClient(
        url=os.getenv("URL"),
        username=os.getenv("USERNAME"),
        password=os.getenv("PASSWORD"),
    )

    if not client.login():
        return

    blocking_list = client.get_blocking_list()
    if not blocking_list:
        print("Blocking list unavailable.")
        return

    target_mac = os.getenv("BLOCKING_MAC").lower()
    for entry in blocking_list:
        if entry.get("mac", "").lower() == target_mac:
            print("Found target:", entry)
            print(client.toggle_entry(entry))
            print("Done.")
            break
    else:
        print("Target MAC not found.")


if __name__ == "__main__":
    main()
