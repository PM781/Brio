"""Who can see what. This is the ONE place to change access rules.

Each role maps to the modules (sections of the app) it may use. 'admin' always gets everything.
Current rules (confirmed, but may still be corrected):
  - manager:    everything except Administration (Users, Corrections & audit)
  - accountant: Overview, the Staff register, and Accounts
  - labourer:   Overview, Operations, and their own attendance (see LABOURER_SEES_PAY below)
"""

MODULES = [
    "dashboard", "reports", "tickets", "production", "stock", "diesel",
    "outstanding", "expenses", "labour", "staff", "attendance", "payroll",
    "murugan", "assistant", "corrections", "users", "myrecord",
]

_OVERVIEW = {"dashboard", "reports"}
_OPERATIONS = {"tickets", "production", "stock", "diesel"}
_ACCOUNTS = {"outstanding", "expenses", "labour", "murugan"}
_ADMINISTRATION = {"users", "corrections"}

PERMISSIONS = {
    "admin": set(MODULES) - {"myrecord"},
    "manager": set(MODULES) - _ADMINISTRATION - {"myrecord"},
    "accountant": _OVERVIEW | {"staff"} | _ACCOUNTS,
    "labourer": _OVERVIEW | _OPERATIONS | {"myrecord"},
    # Old role from the first version, kept so existing logins keep working. Not assignable any more.
    "data_entry": _OVERVIEW | _OPERATIONS | {"outstanding", "expenses"},
}

# Roles that can be given to a user.
ROLES = ["admin", "manager", "accountant", "labourer"]

# Still undecided: whether a labourer's own record shows their earned pay/advances, or only attendance.
# Flip to False the moment that's settled either way; nothing else needs to change.
LABOURER_SEES_PAY = True


def modules_for(role: str) -> list[str]:
    return sorted(PERMISSIONS.get(role, set()))
