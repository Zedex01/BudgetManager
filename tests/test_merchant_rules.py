from project.worker import Worker

def setup():
    worker = Worker()

    #IMPORTANT: Wipe tables for repeatable tests
    worker._wipe_db()

    #initalize database:
    worker._init_db()

    #import data:
    worker.import_transactions("Statements/csv73495.csv")

    #Add Merchants:
    worker.add_merchant("Bluewrist")
    worker.add_merchant("Tim Hortons")
    worker.add_merchant("Amazon")
    worker.add_merchant("Allstate")

    """
    Generated Merhcant Table:
    id Name
    1   Bluewrist
    2   Tim Hortons
    3   Amazon
    4   Allstate
    """

    return worker


def run_tests():

    #Check Tests:

    #Add Tests:
    print("\nAdd Tests:")
    test_add_merchant_rule_DEFAULT()
    test_add_merchant_rule_EXACT()
    test_add_merchant_rule_DUPLICATE()
    test_add_merchant_rule_UNKNOWN_ID() #***
    test_add_merchant_rule_REPEAT_PATTERN()
    test_add_merchant_rule_NULL_PATTERN()

    #Edit Tests:
    print("\nEdit Tests:")
    test_edit_merchant_rule_DEFAULT()
    test_edit_merchant_rule_NO_RULE()
    test_edit_merchant_rule_NO_MERCHANT()
    test_edit_merchant_rule_NULL_PATTERN()
    test_edit_merchant_rule_INVALID_TYPE()
    test_edit_merchant_rule_DUPLICATE()

    #Delete Tests:
    print("\nDelete Tests:")
    test_delete_merchant_rule_DEFAULT()
    test_delete_merchant_rule_INVALID_ID()
    
# ==== TESTS ====
# === Add Merchant Rule ===
def test_add_merchant_rule_DEFAULT():
    worker = setup()

    exists, idx, status = worker.add_merchant_rule(2, "TIM HORTONS")

    assert exists
    assert idx is not None
    assert status == "SUCCESS"

    print("✓ test_add_merchant_rule DEFAULT passed")

def test_add_merchant_rule_EXACT():
    worker = setup()

    exists, idx, status = worker.add_merchant_rule(1, "BLUEWRIST INC")

    assert exists
    assert idx is not None
    assert status == "SUCCESS"

    print("✓ test_add_merchant_rule EXACT passed")

def test_add_merchant_rule_DUPLICATE():
    worker = setup()

    worker.add_merchant_rule(2, "TIM HORTONS")
    
    exists, idx, status = worker.add_merchant_rule(2, "TIM HORTONS")

    assert exists
    assert idx is not None
    assert status == "ALREADY_EXISTS"
    
    print("✓ test_add_merchant_rule DUPLICATE passed")

def test_add_merchant_rule_UNKNOWN_ID():
    worker = setup()

    exists, idx1, status = worker.add_merchant_rule(9999,"SomePattern")
    #print("DEBUG: status = ", status )
    assert not exists
    assert idx1 is None
    assert status == "UNKNOWN_ID"

    exists, idx2, status = worker.add_merchant_rule(None,"SomeOtherPattern")
    #print("DEBUG: status = ", status )
    assert not exists
    assert idx2 is None
    assert status == "UNKNOWN_ID"
    
    print("✓ test_add_merchant_rule UNKNOWN_ID passed")

def test_add_merchant_rule_REPEAT_PATTERN():
    worker = setup()

    worker.add_merchant_rule(1, "TIM HORTONS")
    exists, idx, status = worker.add_merchant_rule(2, "TIM HORTONS", "EXACT")

    assert exists
    assert idx is not None
    assert status == "REPEAT_PATTERN"

    print("✓ test_add_merchant_rule REPEAT_PATTERN passed")

def test_add_merchant_rule_NULL_PATTERN():
    worker = setup()

    exists1, idx1, status1 = worker.add_merchant_rule(1, "")
    exists2, idx2, status2 = worker.add_merchant_rule(1, "     ")
    exists3, idx3, status3 = worker.add_merchant_rule(1, "\t")
    exists4, idx4, status4 = worker.add_merchant_rule(1, None)

    stats = [status1, status2, status3, status4]

    assert stats == ["NULL_PATTERN", "NULL_PATTERN", "NULL_PATTERN", "NULL_PATTERN"]

    print("✓ test_add_merchant_rule NULL_PATTERN passed")

# === Edit Merchant Rule ===
# 	edit_merchant_rule(self, rule_id, new_merchant_id, new_pattern, new_match_type: str | None = "LIKE") -> tuple[bool, int, str]:

def test_edit_merchant_rule_DEFAULT():
    worker = setup()
    worker.add_merchant_rule(1, "Tim Hortons")

    exists, idx, status = worker.edit_merchant_rule(1, 2, "TIM HORTONS")

    assert exists
    assert idx is not None
    assert status == "SUCCESS"

    print("✓ test_edit_merchant_rule DEFAULT passed")

def test_edit_merchant_rule_NO_RULE():
    worker = setup()
    worker.add_merchant_rule(1, "Tim Hortons")

    exists, idx, status = worker.edit_merchant_rule(999,888,"PATTERN", "EXACT")

    assert not exists
    assert not idx
    assert status == "INVALID_MERCHANT_RULE"

    print("✓ test_edit_merchant_rule INVALID_MERCHANT_RULE passed")

def test_edit_merchant_rule_NO_MERCHANT():
    worker = setup()
    worker.add_merchant_rule(1, "Tim Hortons")

    exists, idx, status = worker.edit_merchant_rule(1, 9999, "SomePattern")

    assert not exists
    assert not idx
    assert status == "INVALID_MERCHANT"

    print("✓ test_edit_merchant_rule INVALID_MERCHANT passed")

def test_edit_merchant_rule_NULL_PATTERN():
    worker = setup()
    worker.add_merchant_rule(1, "Tim Hortons")

    exists, idx, status = worker.edit_merchant_rule(1,2, "")
    assert status == "NULL_PATTERN"

    exists, idx, status = worker.edit_merchant_rule(1,2, "\t")
    assert status == "NULL_PATTERN"

    exists, idx, status = worker.edit_merchant_rule(1,2, "    ")
    assert status == "NULL_PATTERN"

    exists, idx, status = worker.edit_merchant_rule(1,2, "\n")
    assert status == "NULL_PATTERN"

    print("✓ test_edit_merchant_rule NULL_PATTERN passed")

def test_edit_merchant_rule_INVALID_TYPE():
    worker=setup()
    worker.add_merchant_rule(1, "Tim Hortons")

    exists, idx, status = worker.edit_merchant_rule(1,2,"TIM HORTONS", "OTHER")

    assert status == "INVALID_TYPE"

    print("✓ test_edit_merchant_rule INVALID_TYPE passed")

def test_edit_merchant_rule_DUPLICATE():
    worker=setup()
    worker.add_merchant_rule(1,"Tim Hortons")
    worker.add_merchant_rule(2,"PAYROLL")

    exists, idx, status = worker.edit_merchant_rule(1,1,"PAYROLL")
    
    assert status == "REPEAT_PATTERN"
    
    print("✓ test_edit_merchant_rule DUPLICATE passed")

# ==== Delete Merchant Rule ====
def test_delete_merchant_rule_DEFAULT():
    worker = setup()
    worker.add_merchant_rule(1, "TIM HORTONS")

    #Test
    exists, idx, status = worker.delete_merchant_rule(1)
    
    assert not exists
    assert not idx
    assert status == "SUCCESS"

    print("✓ test_delete_merchant_rule DEFAULT passed")

def test_delete_merchant_rule_INVALID_ID():
    worker = setup()
    worker.add_merchant_rule(1, "TIM HORTONS")

    #Test Wrong data type
    exists, idx, status = worker.delete_merchant_rule("")
    
    assert not exists
    assert not idx
    assert status == "INVALID_ID"


    #Test non-existant rule
    exists, idx, status = worker.delete_merchant_rule(2)
    
    assert not exists
    assert not idx
    assert status == "INVALID_ID"

    print("✓ test_delete_merchant_rule INVALID_ID passed")

if __name__ == "__main__":
    run_tests()