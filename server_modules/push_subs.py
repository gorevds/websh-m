"""Per-user push subscription persistence.

Subscriptions are keyed by user; within each user list they are deduped
by endpoint so that re-subscribing the same browser/device does not
create a stale duplicate. All mutations go through
``StateStore.update`` so the read-modify-write cycle is atomic — two
concurrent ``add()`` calls cannot race and lose each other's
subscriptions the way independent read/write sequences could.

State layout (under the ``push_subscriptions`` key)::

    {
      "alice": [
        {"device": "iphone", "subscription": {...}, "added_at": 1234567890},
        ...
      ],
      "bob":   [...]
    }
"""

import time


class PushSubs:
    KEY = "push_subscriptions"

    def __init__(self, store):
        self._store = store

    def add(self, user: str, device: str, subscription: dict) -> None:
        """Persist ``subscription`` under ``user``, deduped by endpoint."""

        def _m(data):
            all_subs = data.get(self.KEY, {})
            user_subs = [
                s
                for s in all_subs.get(user, [])
                if s["subscription"]["endpoint"] != subscription["endpoint"]
            ]
            user_subs.append(
                {
                    "device": device,
                    "subscription": subscription,
                    "added_at": int(time.time()),
                }
            )
            all_subs[user] = user_subs
            data[self.KEY] = all_subs

        self._store.update(_m)

    def remove_by_endpoint(self, endpoint: str) -> None:
        """Drop any subscription matching ``endpoint`` across all users.

        Used both for explicit unsubscribe and as the 410-cleanup
        callback wired into ``WebPush.send``.
        """

        def _m(data):
            all_subs = data.get(self.KEY, {})
            for user, lst in list(all_subs.items()):
                all_subs[user] = [s for s in lst if s["subscription"]["endpoint"] != endpoint]
            data[self.KEY] = all_subs

        self._store.update(_m)

    def list_for_user(self, user: str) -> list:
        all_subs = self._store.read().get(self.KEY, {})
        return list(all_subs.get(user, []))
