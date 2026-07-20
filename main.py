from project.worker import Worker
import sys

#To download csv:
	#My Account > Account Services > Download Transactions


if __name__ == "__main__":
	worker = Worker()
	#worker.import_transactions()

	# === Merchants ===
	#worker.add_merchant("Bluewrist")
	#worker.add_merchant("Tim Hortons")
	#worker.add_merchant("Insurance")
	#worker.delete_merchant(2)

	# === Merchant Rules ===
	#ADD
	#worker.add_merchant_rule(2, "EI", "EXACT")
	#worker.add_merchant_rule(2,"BLUEWRIST INC ", "EXACT")
	#worker.add_merchant_rule(1, "TIM HORTONS")
	
	#EDIT
	#worker.edit_merchant_rule(67, 68, "SomePattern")
	#worker.edit_merchant_rule(11, 1,"EI", "EXACT")
	#worker.edit_merchant_rule(10, 1,"BLUEWRIST INC ", "EXACT")

	#DELETE
	#worker.delete_merchant_rule(1)

	#UPDATE
	worker.update_merchants(refresh_all=True)

	sys.exit(0)

	#print Transactions
	transactions = worker.get_transactions(merchant_id=2)
	for transaction in transactions:
		print(transaction)
