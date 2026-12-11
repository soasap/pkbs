"""Every member is looked after by one Admin (pk_users.admin_id).

Rule: an active Admin in the member's own city; if none, in the same state; if none, any active Admin.
Among those, the one with the fewest members, so the work is shared fairly.
It runs when a member saves "Where they live", when an admin is removed or suspended (their members move on),
and for the test data.
"""
from app import db

_LOAD = ("SELECT u.id, (SELECT COUNT(*) FROM pk_users m WHERE m.admin_id = u.id) AS n "
         "FROM pk_users u LEFT JOIN pk_profiles p ON p.user_id = u.id "
         "WHERE u.role = 2 AND u.is_active = 1")


def pick_admin(city: str | None, state: str | None, exclude: int | None = None):
    for extra, params in ((" AND LOWER(p.city) = ? AND p.state = ?", ((city or "").lower(), state)),
                          (" AND p.state = ?", (state,)),
                          ("", ())):
        if params and not all(params):
            continue
        sql = _LOAD + extra + (" AND u.id <> ?" if exclude else "") + " ORDER BY n, u.id LIMIT 1"
        row = db.query(sql, (*params, *((exclude,) if exclude else ())), one=True)
        if row:
            return row["id"]
    return None


def assign(uid: int, force: bool = False) -> int | None:
    """Give member uid an Admin (keeps the current one unless force=True). Returns the admin id."""
    u = db.query("SELECT u.role, u.admin_id, p.city, p.state FROM pk_users u "
                 "LEFT JOIN pk_profiles p ON p.user_id = u.id WHERE u.id = ?", (uid,), one=True)
    if not u or u["role"] != 1 or (u["admin_id"] and not force):
        return u and u["admin_id"]
    admin_id = pick_admin(u["city"], u["state"])
    db.execute("UPDATE pk_users SET admin_id = ? WHERE id = ?", (admin_id, uid))
    return admin_id


def move_members_of(admin_id: int) -> int:
    """An admin was removed or suspended: hand each of their members to another admin. Returns how many moved."""
    rows = db.query("SELECT u.id, p.city, p.state FROM pk_users u LEFT JOIN pk_profiles p ON p.user_id = u.id "
                    "WHERE u.admin_id = ?", (admin_id,))
    for r in rows:
        db.execute("UPDATE pk_users SET admin_id = ? WHERE id = ?",
                   (pick_admin(r["city"], r["state"], exclude=admin_id), r["id"]))
    return len(rows)
