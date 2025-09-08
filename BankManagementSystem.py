"""
bank_system.py
Simple console-based account management system implementing features F1-F24.
Note: This is a learning/demo implementation (PIN stored in plain CSV -> not production safe).
"""

import csv
import os
import sys
import uuid
from datetime import datetime, date

ACCOUNTS_FILE = "accounts.csv"
TRANSACTIONS_FILE = "transactions.csv"
ADMIN_PIN = "9999"           # admin-only actions require this PIN (change as you like)
DEFAULT_DAILY_LIMIT = 50000  # default daily transaction cap


def ensure_files():
    if not os.path.exists(ACCOUNTS_FILE):
        with open(ACCOUNTS_FILE, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["ID","Name","Age","Active","Type","Balance","PIN","CreatedDate","DailyLimit"])
    if not os.path.exists(TRANSACTIONS_FILE):
        with open(TRANSACTIONS_FILE, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["TxID","Date","Time","AccID","TxType","Amount","ToAcc","BalanceAfter","Desc"])


def load_accounts():
    accounts = []
    if not os.path.exists(ACCOUNTS_FILE):
        return accounts
    with open(ACCOUNTS_FILE, newline="") as f:
        reader = csv.DictReader(f)
        for r in reader:
            accounts.append({
                "ID": r["ID"],
                "Name": r["Name"],
                "Age": int(r["Age"]),
                "Active": r["Active"] == "True",
                "Type": r["Type"],
                "Balance": float(r["Balance"]),
                "PIN": r["PIN"],
                "CreatedDate": r.get("CreatedDate",""),
                "DailyLimit": float(r.get("DailyLimit", DEFAULT_DAILY_LIMIT))
            })
    return accounts


def save_accounts(accounts):
    with open(ACCOUNTS_FILE, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["ID","Name","Age","Active","Type","Balance","PIN","CreatedDate","DailyLimit"])
        for a in accounts:
            writer.writerow([a["ID"], a["Name"], a["Age"], a["Active"], a["Type"], a["Balance"], a["PIN"], a["CreatedDate"], a["DailyLimit"]])


def log_transaction(acc_id, tx_type, amount, to_acc="", balance_after=0.0, desc=""):
    txid = str(uuid.uuid4())[:8]
    now = datetime.now()
    with open(TRANSACTIONS_FILE, "a", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([txid, now.date().isoformat(), now.time().strftime("%H:%M:%S"), acc_id, tx_type, f"{amount:.2f}", to_acc, f"{balance_after:.2f}", desc])


def get_account(accounts, acc_id):
    for a in accounts:
        if a["ID"] == acc_id:
            return a
    return None


def create_account(accounts):
    # F19 Age verification at creation
    acc_id = input("Enter new account ID: ").strip()
    if get_account(accounts, acc_id):
        print("Account ID already exists.")
        return
    name = input("Name: ").strip()
    age = int(input("Age: ").strip())
    if age < 18:
        print("❌ Error: Must be 18 or older to create an account.")
        return
    acc_type = input("Account type (Savings/Current) [Savings]: ").strip() or "Savings"
    initial_deposit = float(input("Initial deposit (>=500): ").strip() or "0")
    if initial_deposit < 500:
        print("Initial deposit must be >= 500 (minimum balance).")
        return
    pin = input("Set 4-digit PIN (example: 1234): ").strip()
    created = date.today().isoformat()
    accounts.append({
        "ID": acc_id,
        "Name": name,
        "Age": age,
        "Active": True,
        "Type": acc_type,
        "Balance": float(initial_deposit),
        "PIN": pin,
        "CreatedDate": created,
        "DailyLimit": DEFAULT_DAILY_LIMIT
    })
    log_transaction(acc_id, "DEPOSIT", initial_deposit, "", initial_deposit, "Initial deposit")
    print("✅ Account created.")


def search_by_name(accounts):
    # F1
    q = input("Enter name to search: ").strip().lower()
    matches = [a for a in accounts if q in a["Name"].lower()]
    if not matches:
        print("No accounts found.")
        return
    for a in matches:
        print(a)


def list_active_accounts(accounts):
    # F2
    for a in accounts:
        if a["Active"]:
            print(a)


def list_closed_accounts(accounts):
    # F3
    for a in accounts:
        if not a["Active"]:
            print(a)


def account_type_upgrade(accounts):
    # F4
    acc_id = input("Account ID to upgrade: ").strip()
    a = get_account(accounts, acc_id)
    if not a:
        print("Not found.")
        return
    new_type = input("New account type (Savings/Current): ").strip()
    a["Type"] = new_type
    print("✅ Account type updated.")


def reopen_closed_account(accounts):
    # F5
    acc_id = input("Account ID to reopen: ").strip()
    a = get_account(accounts, acc_id)
    if not a:
        print("Not found.")
        return
    if a["Active"]:
        print("Account is already active.")
        return
    a["Active"] = True
    print("✅ Account reopened.")


def sum_transactions_for_day(acc_id, tx_types=("WITHDRAWAL","DEPOSIT")):
    # returns sum of absolute amounts for given tx_types today for account (used for daily limit)
    today = date.today().isoformat()
    total = 0.0
    if not os.path.exists(TRANSACTIONS_FILE):
        return 0.0
    with open(TRANSACTIONS_FILE, newline="") as f:
        reader = csv.DictReader(f)
        for r in reader:
            if r["AccID"] == acc_id and r["Date"] == today and r["TxType"].upper() in tx_types:
                total += abs(float(r["Amount"]))
    return total


def authenticate_pin(account):
    pin = input("Enter PIN: ").strip()
    if pin == account["PIN"]:
        return True
    print("❌ Wrong PIN.")
    return False


def withdraw(accounts):
    acc_id = input("Account ID to withdraw from: ").strip()
    a = get_account(accounts, acc_id)
    if not a or not a["Active"]:
        print("Account not found or inactive.")
        return
    if not authenticate_pin(a):
        return
    amount = float(input("Amount to withdraw: ").strip())
    # F8 Minimum balance check (prevent withdrawal if it would reduce balance below 500)
    if a["Balance"] - amount < 500:
        print("❌ Withdrawal would reduce balance below minimum (500). Cancelled.")
        return
    # F10 daily transaction limit
    today_sum = sum_transactions_for_day(acc_id, ("WITHDRAWAL",))
    if today_sum + amount > a["DailyLimit"]:
        print(f"❌ Exceeds daily transaction limit ({a['DailyLimit']}).")
        return
    a["Balance"] -= amount
    log_transaction(acc_id, "WITHDRAWAL", amount, "", a["Balance"], "Cash withdrawal")
    print("✅ Withdrawal successful. New balance:", a["Balance"])


def deposit(accounts):
    acc_id = input("Account ID to deposit into: ").strip()
    a = get_account(accounts, acc_id)
    if not a or not a["Active"]:
        print("Account not found or inactive.")
        return
    # For deposit we can optionally require PIN. We'll require it.
    if not authenticate_pin(a):
        return
    amount = float(input("Amount to deposit: ").strip())
    today_sum = sum_transactions_for_day(acc_id, ("DEPOSIT",))
    if today_sum + amount > a["DailyLimit"]:
        print(f"❌ Exceeds daily transaction limit ({a['DailyLimit']}).")
        return
    a["Balance"] += amount
    log_transaction(acc_id, "DEPOSIT", amount, "", a["Balance"], "Cash deposit")
    print("✅ Deposit successful. New balance:", a["Balance"])


def transfer_funds(accounts):
    # F11 Transfer funds
    from_id = input("From Account ID: ").strip()
    to_id = input("To Account ID: ").strip()
    a_from = get_account(accounts, from_id)
    a_to = get_account(accounts, to_id)
    if not a_from or not a_to or not a_from["Active"] or not a_to["Active"]:
        print("Accounts invalid or inactive.")
        return
    if not authenticate_pin(a_from):
        return
    amount = float(input("Amount to transfer: ").strip())
    # min balance check on from account
    if a_from["Balance"] - amount < 500:
        print("❌ Transfer would drop source below min balance.")
        return
    # daily limit check for from account
    today_sum = sum_transactions_for_day(from_id, ("WITHDRAWAL",))
    if today_sum + amount > a_from["DailyLimit"]:
        print("❌ Exceeds daily limit for source account.")
        return
    a_from["Balance"] -= amount
    a_to["Balance"] += amount
    log_transaction(from_id, "TRANSFER_OUT", amount, to_id, a_from["Balance"], f"Transfer to {to_id}")
    log_transaction(to_id, "TRANSFER_IN", amount, from_id, a_to["Balance"], f"Transfer from {from_id}")
    print("✅ Transfer complete.")


def transaction_history_viewer():
    # F12
    acc_id = input("Show transactions for Account ID: ").strip()
    if not os.path.exists(TRANSACTIONS_FILE):
        print("No transactions available.")
        return
    with open(TRANSACTIONS_FILE, newline="") as f:
        reader = csv.DictReader(f)
        found = False
        for r in reader:
            if r["AccID"] == acc_id:
                found = True
                print(r)
        if not found:
            print("No transactions for this account.")


def average_balance_calculator(accounts):
    # F13
    if not accounts:
        print("No accounts.")
        return
    s = sum(a["Balance"] for a in accounts)
    avg = s / len(accounts)
    print(f"Average balance across all accounts: {avg:.2f}")


def youngest_oldest_holder(accounts):
    # F14 & F15
    if not accounts:
        print("No accounts.")
        return
    ages = sorted(accounts, key=lambda x: x["Age"])
    print("Youngest account holder:", ages[0])
    print("Oldest account holder:", ages[-1])


def top_n_by_balance(accounts):
    # F16
    n = int(input("Top N accounts by balance, N = ").strip())
    sorted_acc = sorted(accounts, key=lambda x: x["Balance"], reverse=True)
    for a in sorted_acc[:n]:
        print(a)


def pin_protection_change(accounts):
    # F17: allow user to change PIN (basic)
    acc_id = input("Account ID to change PIN: ").strip()
    a = get_account(accounts, acc_id)
    if not a:
        print("Not found.")
        return
    if not authenticate_pin(a):
        return
    new_pin = input("Enter new PIN: ").strip()
    a["PIN"] = new_pin
    print("✅ PIN updated.")


def export_accounts_to_file(accounts):
    # F18 export
    filename = input(f"Filename to export to [{ACCOUNTS_FILE}]: ").strip() or ACCOUNTS_FILE
    with open(filename, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["ID","Name","Age","Active","Type","Balance","PIN","CreatedDate","DailyLimit"])
        for a in accounts:
            writer.writerow([a["ID"], a["Name"], a["Age"], a["Active"], a["Type"], f"{a['Balance']:.2f}", a["PIN"], a["CreatedDate"], a["DailyLimit"]])
    print("✅ Exported.")


def import_accounts_from_file():
    # F24
    filename = input(f"Filename to import from [{ACCOUNTS_FILE}]: ").strip() or ACCOUNTS_FILE
    if not os.path.exists(filename):
        print("File not found.")
        return []
    accounts = []
    with open(filename, newline="") as f:
        reader = csv.DictReader(f)
        for r in reader:
            accounts.append({
                "ID": r["ID"],
                "Name": r["Name"],
                "Age": int(r["Age"]),
                "Active": r["Active"] == "True",
                "Type": r["Type"],
                "Balance": float(r["Balance"]),
                "PIN": r["PIN"],
                "CreatedDate": r.get("CreatedDate",""),
                "DailyLimit": float(r.get("DailyLimit", DEFAULT_DAILY_LIMIT))
            })
    print("✅ Imported accounts from file.")
    return accounts


def rename_account(accounts):
    # F20
    acc_id = input("Account ID to rename: ").strip()
    a = get_account(accounts, acc_id)
    if not a:
        print("Not found.")
        return
    a["Name"] = input("New name: ").strip()
    print("✅ Renamed.")


def count_active_accounts(accounts):
    # F21
    c = sum(1 for a in accounts if a["Active"])
    print("Active accounts count:", c)


def delete_all_accounts(accounts):
    # F22 admin-only
    pin = input("Enter admin PIN to delete ALL accounts: ").strip()
    if pin != ADMIN_PIN:
        print("❌ Wrong admin PIN. Cannot delete.")
        return accounts
    confirm = input("Type 'DELETE ALL' to confirm: ")
    if confirm == "DELETE ALL":
        accounts.clear()
        # Also optionally clear transactions file
        with open(TRANSACTIONS_FILE, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["TxID","Date","Time","AccID","TxType","Amount","ToAcc","BalanceAfter","Desc"])
        print("⚠️ All accounts and transactions deleted.")
    else:
        print("Cancelled.")
    return accounts


def simple_interest_calculator():
    # F9 Simple interest on a given principal, rate and time
    p = float(input("Principal: ").strip())
    r = float(input("Annual rate (%) e.g., 5: ").strip())
    t = float(input("Time (years): ").strip())
    si = p * r * t / 100.0
    print(f"Simple Interest = {si:.2f}, Total = {p+si:.2f}")


def daily_transaction_limit_set(accounts):
    acc_id = input("Account ID to set daily limit: ").strip()
    a = get_account(accounts, acc_id)
    if not a:
        print("Not found.")
        return
    a["DailyLimit"] = float(input("Enter new daily limit: ").strip())
    print("✅ Updated daily limit.")


def export_accounts(accounts):
    export_accounts_to_file(accounts)


def exit_with_autosave(accounts):
    save_accounts(accounts)
    print("💾 Changes saved. Exiting.")
    sys.exit(0)


def main_menu():
    ensure_files()
    accounts = load_accounts()
    menu = {
        "1": ("Search by Name (F1)", lambda: search_by_name(accounts)),
        "2": ("List All Active Accounts (F2)", lambda: list_active_accounts(accounts)),
        "3": ("List All Closed Accounts (F3)", lambda: list_closed_accounts(accounts)),
        "4": ("Account Type Upgrade (F4)", lambda: account_type_upgrade(accounts)),
        "5": ("Reopen Closed Account (F5)", lambda: reopen_closed_account(accounts)),
        "6": ("Transaction Log File (F6) -> view file", lambda: print(open(TRANSACTIONS_FILE).read() if os.path.exists(TRANSACTIONS_FILE) else "No log")),
        "7": ("Search by Account Number (F7)", lambda: print(get_account(accounts, input("ID: ").strip()) or "Not found.")),
        "8": ("Minimum Balance Check - Withdraw (F8)", lambda: withdraw(accounts)),
        "9": ("Simple Interest Calculator (F9)", lambda: simple_interest_calculator()),
        "10":("Daily Transaction Limit Set/View (F10)", lambda: daily_transaction_limit_set(accounts)),
        "11":("Transfer Funds (F11)", lambda: transfer_funds(accounts)),
        "12":("Transaction History Viewer (F12)", lambda: transaction_history_viewer()),
        "13":("Average Balance Calculator (F13)", lambda: average_balance_calculator(accounts)),
        "14":("Youngest & Oldest Holder (F14,F15)", lambda: youngest_oldest_holder(accounts)),
        "16":("Top N Accounts by Balance (F16)", lambda: top_n_by_balance(accounts)),
        "17":("PIN/Password Protection Change (F17)", lambda: pin_protection_change(accounts)),
        "18":("Export Accounts to File (F18)", lambda: export_accounts_to_file(accounts)),
        "19":("Create Account (with age verification) (F19)", lambda: create_account(accounts)),
        "20":("Rename Account Holder (F20)", lambda: rename_account(accounts)),
        "21":("Count Active Accounts (F21)", lambda: count_active_accounts(accounts)),
        "22":("Delete All Accounts (Admin only) (F22)", lambda: globals().update(accounts=delete_all_accounts(accounts))),
        "23":("System Exit with Autosave (F23)", lambda: exit_with_autosave(accounts)),
        "24":("Import Accounts from File (F24)", lambda: globals().update(accounts=import_accounts_from_file())),
        "25":("Deposit (helper)", lambda: deposit(accounts)),
        "0":("Save & Exit (shortcut)", lambda: exit_with_autosave(accounts)),
    }
    while True:
        print("\n--- Bank System Menu ---")
        for k in sorted(menu.keys(), key=lambda x: (int(x) if x.isdigit() else x)):
            print(k, "-", menu[k][0])
        choice = input("Choose option: ").strip()
        action = menu.get(choice)
        if action:
            try:
                action[1]()
            except Exception as e:
                print("Error:", e)
        else:
            print("Invalid choice.")


if __name__ == "__main__":
    main_menu()
