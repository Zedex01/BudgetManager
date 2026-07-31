from project.worker import Worker

def setup():
    worker = Worker()

    #IMPORTANT: Wipe tables for repeatable tests
    worker._wipe_db()

    #initalize database:
    worker._init_db()

    #import data:
    worker.import_transactions("Statements/csv73495.csv")

    return worker

def run_tests():
    test_add_merchant_DEFAULT()

# ==== TESTS ====
# === Add Merchant===
def test_add_merchant_DEFAULT():
    worker = setup()

    exists, idx, status = worker.add_merchant("Tim Hortons")

    assert exists
    assert idx
    assert status == "SUCCESS"

# === Edit Merchant ===

# === Delete Merchant ===

# === Leftover ===

def test_add_merchant_rule_DEFAULT():
    worker = setup()

    exists, idx, status = worker.add_merchant_rule(2, "TIM HORTONS")

    assert exists
    assert idx is not None
    assert status == "SUCCESS"

    print("✓ test_add_merchant DEFAULT passed")



if __name__ == "__main__":
    run_tests()