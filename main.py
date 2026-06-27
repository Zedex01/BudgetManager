import sys, platform, sqlite3, hashlib, datetime
from pathlib import Path
import pandas as pd

from src.Config import Config

#To download csv:
	#My Account > Account Services > Download Transactions

class Worker:
	def __init__(self):

		#Get arguments
		self.argv = sys.argv[1:]	

		#get platform (windows\linux\etc)
		self.platform = platform.system().lower()

		#get root dir
		self.root = _get_root()

		#Statements folder generation:
		statements_dir_name = "Statements"
		self.statements_dir = Path(self.root) / statements_dir_name
		if not (self.statements_dir.exists() and self.statements_dir.is_dir()):

			#If it is a file, delete it first
			if self.statements_dir.is_file():
				self.statements_dir.unlink()

			#Create directory
			self.statements_dir.mkdir(exist_ok=True) 

			#Check for succesful creation
			if self.statements_dir.exists():
				print("[+] 'Statements' directory created")
			else:
				print("[-] ERROR: unable to create 'Statements' directory")
				sys.exit(1)

		#Config File Generation:
		default_config = "[Sample]\nsome_var: some_val\n"
		config_path = Path(self.root) / "config.ini"
		self.config = Config(config_path)
		self.config.gen()
		
		#Try Connecting to the db
		self._init_db()

		print("[+] Setup Complete")

	# ==== DATABASE ====
	def _init_db(self):

		#Setup db:
		self.db = Path(self.root) / "data.db"

		#Connect to database. If it does not exist, it creates one:
		conn = sqlite3.connect(self.db)
		cursor = conn.cursor() #define cursor

		#Enable FOREGIN KEYS
		cursor.execute("PRAGMA foreign_keys = ON;")



		#Create Merchants Table:
		#	id - index
		#	name - human-readable text/display name
		create_merchants_table_query = """
		CREATE TABLE IF NOT EXISTS merchants (
			id INTEGER PRIMARY KEY AUTOINCREMENT,
			name TEXT UNIQUE NOT NULL
			)
		"""

		#Merchant Rules, used to define different patterns for a specific merchant
		create_merchant_rules_table_query="""
		CREATE TABLE IF NOT EXISTS merchant_rules (
			id INTEGER PRIMARY KEY AUTOINCREMENT,
			merchant_id INTEGER NOT NULL,
			pattern TEXT NOT NULL,
			FOREIGN KEY (merchant_id)
				REFERENCES merchants(id)
				ON DELETE CASCADE
			)
		"""

		#If transactions table does not exist, create it:
		cursor.execute("""
		CREATE TABLE IF NOT EXISTS transactions (
		    id INTEGER PRIMARY KEY AUTOINCREMENT,
		    hash TEXT UNIQUE,
		    account_type TEXT,
		    account_number TEXT,
		    transaction_date TEXT,
		    description1 TEXT,
		    description2 TEXT,
		    amount_cad REAL,
		    amount_usd REAL,
			merchant_id INTEGER,
			FOREIGN KEY (merchant_id)
				REFERENCES merchants(id)
				ON DELETE SET NULL
		)
		""")

		cursor.execute(create_merchants_table_query) #create the merchant table
		cursor.execute(create_merchant_rules_table_query) #create the merchant_rules table

		#TODO: Create Categories Table

		conn.commit() #Commit Changes to db
		conn.close() #Close database

	def _read_transactions(self):
		conn = sqlite3.connect(self.db) #connect to db
		cursor = conn.cursor() #ref to db

		cursor.execute("SELECT * FROM transactions")
		rows = cursor.fetchall()

		print("============= Data ===============")
		for row in rows:
			print(row)

		conn.close()	


#============ Merchants =======================

# === Merchants ===
	def add_merchant(self, name:str):

		conn = sqlite3.connect(self.db)
		cursor = conn.cursor()

		#add new merchant (if new)
		cursor.execute("""
		INSERT OR IGNORE INTO merchants (name)
		VALUES (?)
		""", (name,))
		conn.commit()

		#Get id of the merchant
		cursor.execute("""
		SELECT id FROM merchants WHERE name = ?
		""", (name,))
		merchant_id = cursor.fetchone()[0]
		conn.close()

		return merchant_id
	
	def edit_merchant(self, merchant_id: int, new_name: str):
		conn = sqlite3.connect(self.db)
		cursor = conn.cursor()

		cursor.execute("""
		UPDATE merchants
		SET name = ?
		WHERE id = ?
		""", (new_name, merchant_id,))

		conn.commit()
		conn.close()

	def delete_merchant(self, merchant_id: int):
		conn = sqlite3.connect(self.db)
		cursor = conn.cursor()
		cursor.execute("PRAGMA foreign_keys = ON;")

		cursor.execute("""
		DELETE FROM merchants
		WHERE id = ?
		""", (merchant_id,))

		conn.commit()
		conn.close()
# === Merchant Rules ===
#TODO:
	def add_merchant_rule(self, merchant_id, pattern):
		conn = sqlite3.connect(self.db)
		cursor = conn.cursor()

		cursor.execute("""
		INSERT into merchant_rules (
			merchant_id,
			pattern) Values (?,?)
		""", (merchant_id, pattern,) )
		
		conn.commit()
		conn.close()

	def edit_merchant_rule(self, id, new_merchant_id, new_pattern):
		conn = sqlite3.connect(self.db)
		cursor = conn.cursor()
		cursor.execute("PRAGMA foreign_keys = ON;")

		cursor.execute("""
		DELETE FROM merchant_rules
		WHERE id = ?
		""", (id,))

		conn.commit()
		conn.close()

	def delete_merchant_rule(self, id):
		conn = sqlite3.connect(self.db)
		cursor = conn.cursor()
		cursor.execute("PRAGMA foreign_keys = ON;")

		cursor.execute("""
		DELETE FROM merchant_rules
		WHERE id = ?
		""", (id,))

		conn.commit()
		conn.close()

#==============================================

	#Get transactions with filters
	def get_transactions(self,
		account_type: str | None = None,
		transaction_type: str | None = None,
		start_date: str | None = None,
		end_date: str | None = None,
		text: str | None = None,
		merchant: str | None = None,
		category: str | None = None
		):

		#Query order has to be in order SELECT, WHERE, ORDER
		#WHERE account_type = 'Savings' or account_type = 'Visa'
		#AND description1 LIKE '%PAYROLL%'

		query = ["SELECT account_type, transaction_date, description1, description2, amount_cad, amount_usd FROM transactions\n"]
	
		params = [] #WHERE Parameters

		#Add others:
		if account_type:
			params.append(f"account_type = '{account_type}'\n")
		
		#TODO: fix this/make useful
		if transaction_type:
			if transaction_type.lower() == 'debit':
				type = '<'
			elif transaction_type.lower() == 'credit':
				type = '>'
			else:
				print("[-] ERROR: unknown transaction type")
				sys.exit(1)
			
			params.append(f"amount_cad {type} 0\n")

		#Time range
		if start_date:
			params.append(f"transaction_date >= '{start_date}'\n")
		if end_date:
			params.append(f"transaction_date <= '{end_date}'\n")

		if text:
			params.append(f"(description1 LIKE '%{text}%' OR description2 LIKE '%{text}%')\n")

		#Build WHERE
		for idx, param in enumerate(params):
			#Handle Where vs AND
			if idx == 0:
				query.append("WHERE ")
			else:
				query.append("AND ")

			#Append the parameter
			query.append(param)
			
		#Add ORDER
		query.append(f"ORDER BY transaction_date")

		#Join everything together, convert list to string
		query = "".join(query)

		print("==== SQL QUERY =====")
		print(query)
		print("====================")

		conn = sqlite3.connect(self.db) #connect to db
		cursor = conn.cursor() #create a cursor
		cursor.execute(query) #run query
		rows = cursor.fetchall() #get results
		return rows

	def import_transactions(self):

		#prompt for csv file:
		statement = _prompt_for_csv(self.statements_dir)

		#read csv to data frame:
		df = pd.read_csv(statement, index_col=False)

		inserted = 0
		skipped = 0

		#Connect to db
		conn = sqlite3.connect(self.db)

		for _, row in df.iterrows():
			success = self._insert_transaction(conn, row)

			if success:
				inserted += 1
			else:
				skipped += 1

		conn.commit()
		conn.close()

		return {
			"inserted": inserted,
			"skipped": skipped
		}

	def _insert_transaction(self, conn, row):
		_hash = self._get_hash(row)
		_date = self._normalize_date(str(row["Transaction Date"]))

		cursor = conn.cursor()

		try:
			cursor.execute("""
				INSERT INTO transactions (
					hash,
					account_type,
					account_number,
					transaction_date,
					description1,
					description2,
					amount_cad,
					amount_usd
					) VALUES (?,?,?,?,?,?,?,?)
				""", (
					_hash,
					row["Account Type"],
					row["Account Number"],
					_date,
					row["Description 1"],
					row["Description 2"],
					row["CAD$"],
					row["USD$"],
				))

			return True

		except Exception:
			return	False

	def _get_hash(self, row):
		#Generate a unique hash for each transaction row
		# **Prevents duplicates
		base = "|".join([
			str(row["Account Type"]),
			str(row["Account Number"]),
			str(row["Transaction Date"]),
			str(row["Description 1"]).strip().lower(),
			str(row["Description 2"]).strip().lower(),
			str(row["CAD$"]),
			str(row["USD$"]),
		])

		#Gen hash from base
		_hash = hashlib.sha256(base.encode()).hexdigest()

		return _hash

	def _normalize_date(self, date_str:str):
		return datetime.datetime.strptime(date_str, "%m/%d/%Y").strftime("%Y-%m-%d")

	# ==== Helper Functions ====
	def _debug(self):
		print("==== DEBUG ====")
		print("Root: ", self.root)

#Setup
def _get_root():
	#determine root depending on if running as .py or .exe
	if getattr(sys, 'frozen', False):
		root = Path(sys.__MEIPASS).resolve.parent()
	else:
		root = Path(__file__).resolve().parent
	return root

def _prompt_for_csv(init_dir):
	import ctypes
	#temp file prompt:
	import tkinter as tk
	from tkinter import filedialog

	ctypes.windll.shcore.SetProcessDpiAwareness(1)

	#hide the main bg window:
	root = tk.Tk()
	root.withdraw()

	#Remove Icon:
	root.iconify()
	root.update()

	#Prompt for file:
	file_path = filedialog.askopenfilename(
		initialdir=init_dir,
		title="Select statement file",
		filetypes=[("CSV files", "*.csv")]
	)
	root.destroy()

	return file_path

if __name__ == "__main__":
	worker = Worker()
	#worker.import_transactions()
	#worker.add_merchant("Tim Hortons")
	#worker.delete_merchant(5)

	#merchant_rules
	#worker.add_merchant()
	#worker.delete_merchant_rule(3)
	#worker.edit_merchant_rule()

	#transactions = worker.get_transactions(start_date="2026-06-01", end_date="2026-06-30", text="TIM")
	#for transaction in transactions:
	#	print(transaction)
