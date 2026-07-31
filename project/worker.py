import sys, platform, sqlite3, hashlib, datetime
from pathlib import Path
import pandas as pd

#pkgs
from util.config import Config

#To download csv:
	#My Account > Account Services > Download Transactions

class Worker:
	def __init__(self):

		#get platform (windows\linux\etc)
		self.platform = platform.system().lower()

		#get root dir
		self.root = _get_root()

		#Statements folder generation:
		statements_dir_name = "Statements"
		self.statements_dir = Path(self.root).parent / statements_dir_name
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
		config_path = Path(self.root).parent / "config.ini"
		self.config = Config(config_path)
		self.config.gen()
		
		#Try Connecting to the db
		self._init_db()

		#print("[+] Setup Complete")

	# ==== DATABASE ====
	def _init_db(self):

		#Setup db:
		self.db = Path(self.root).parent / "data.db"

		#Connect to database. If it does not exist, it creates one:
		conn, cursor = _connect(self.db)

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
			pattern TEXT UNIQUE NOT NULL,
			match_type TEXT NOT NULL,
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

	def _wipe_db(self):
		#Delete all tables from db
		conn = sqlite3.connect(self.db)
		cursor = conn.cursor()
		cursor.execute("PRAGMA foreign_keys = ON;")

		cursor.execute("""DROP TABLE IF EXISTS merchant_rules""")
		cursor.execute("""DROP TABLE IF EXISTS transactions""")
		cursor.execute("""DROP TABLE IF EXISTS merchants""")
		
		conn.commit()
		conn.close()

#============ Merchants =======================

# === Merchants (Case Insensitve) ===
	#TODO: Make it work with just name
	def merchant_exists(self, merchant_id : int | None = None, name : str | None = None) -> tuple[bool, int | None]:
		
		#Check for Parameter
		if not merchant_id or name:
			return False, None, "NO_PARAMETERS"

		#Check Parameter type
		if not type(merchant_id) == int or type(name) == str:
			return False, None, "INVALID_PARAMETER"
		
		#Connect to Database
		conn, cursor = _connect(self.db)

		conditions = []
		parameters = []

		query = """
		SELECT 1
		FROM merchants
		"""

		if merchant_id:
			conditions.append("id = ?")
			parameters.append(merchant_id)

		if name:
			conditions.append("name = ?")
			parameters.append(name)

		if conditions:
			query += "WHERE " + " AND ".join(conditions)
		query += " LIMIT 1"

		#print(f"DEBUG | merchant_exists |\nQuery: {query}\nParameters: {parameters}")

		#If their are no parameters, return None
		if not parameters:
			return (False, None)

		cursor.execute(query, parameters)

		row = cursor.fetchone()
		conn.close()


		if row:
			return (True, row[0])
		else:
			return (False, None)

	def add_merchant(self, name:str) -> tuple[bool, int, str]:

		conn, cursor = _connect(self.db)

		#Verify name is valid (Not None)
		if name.strip() in ["", None]:
			return False, None, "INVALID_NAME"

		#Verify Name is unique (Case-Insensitive)


		#add new merchant (if new)
		cursor.execute("""
		INSERT OR IGNORE INTO merchants (name)
		VALUES (?)
		""", (name,))
		conn.commit()

		#Verify Merchant was added:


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

# === Merchant Rules (Case Sensitive) ===
	def merchant_rule_exists(self, 
		rule_id=None,
		merchant_id=None,
		pattern=None,
		match_type=None) -> tuple[bool, int | None]:

		#print(f"[DEBUG] | FUNC: merchant_rule_exists | input: {rule_id}, {merchant_id}, {pattern}, {match_type}")

		#Connect to db
		conn, cursor = _connect(self.db)

		#Build query depending on parameters passed in
		query = """
		SELECT id
		FROM merchant_rules
		"""
		conditions = []
		parameters = []

		if rule_id:
			conditions.append("id = ?")
			parameters.append(rule_id)

		if merchant_id:
			conditions.append("merchant_id = ?")
			parameters.append(merchant_id)

		if pattern:
			conditions.append("pattern = ?")
			parameters.append(pattern)

		if match_type:
			conditions.append("match_type = ?")
			parameters.append(match_type)

		if conditions:
			query += "WHERE " + " AND ".join(conditions)
		query += " LIMIT 1"
		
		#execute
		cursor.execute(query, parameters)
		#print("[*] DEBUG:\nQuery: ", query, "\nParameters: ", parameters)

		row = cursor.fetchone() #Get result
		conn.close()

		#If does exist, return True and rule id
		if row:
			return (True, row[0])
		
		else:
			return (False, None)
		
	def add_merchant_rule(self, 
		merchant_id, 
		pattern, 
		match_type: str | None = "LIKE"):

		#Check for Valid Pattern
		if not pattern or pattern.strip() == "":
			return False, None, "NULL_PATTERN"

		# Check if rule already exists:
		exists, idx = self.merchant_rule_exists(merchant_id=merchant_id, pattern=pattern, match_type=match_type)
		if exists:
			#print(f"[*] DUPLICATE Merchant rule already exists:  [{idx}, {merchant_id}, {pattern}, {match_type}]")
			return exists, idx, "ALREADY_EXISTS"

		# Check if the merchant exists
		exists, idx = self.merchant_exists(merchant_id=merchant_id)
		if not exists:
			return exists, idx, "UNKNOWN_ID"

		# Check if pattern already exists for ANY merchant:
		exists, idx = self.merchant_rule_exists(pattern=pattern)
		if exists:
			#print(f"[*] REPEAT PATTERN Merchant rule already exists:  [{idx}, {merchant_id}, {pattern}, {match_type}]")
			return exists, idx, "REPEAT_PATTERN"

		#Connect to db
		conn, cursor = _connect(self.db)

		cursor.execute("""
		INSERT OR IGNORE into merchant_rules (
			merchant_id,
			pattern,
			match_type
			) Values (?,?,?)
		""", (merchant_id, pattern, match_type,) )

		conn.commit()
		conn.close()

		#Verify it was added
		exists, idx = self.merchant_rule_exists(merchant_id=merchant_id, pattern=pattern, match_type=match_type)

		if exists:
			#print(f"[+] Added new rule: [{idx}, {merchant_id}, {pattern}, {match_type}]")
			return exists, idx, "SUCCESS"

		else:
			#print(f"[-] ERROR: Unable to add new rule")
			return exists, idx, "ERROR"
	
	def edit_merchant_rule(self, 
		rule_id, 
		new_merchant_id, 
		new_pattern, 
		new_match_type: str | None = "LIKE") -> tuple[bool, int, str]:

		#Verify that merchant rule already exists:
		exists, idx = self.merchant_rule_exists(rule_id=rule_id)
		if not exists:
			return False, None, "INVALID_MERCHANT_RULE"

		#Verify that the new merchant exists
		exists, idx = self.merchant_exists(new_merchant_id)
		if not exists:
			return False, None, "INVALID_MERCHANT"

		#Verify Pattern is not NULL:
		if not new_pattern or new_pattern.strip() == "":
			return False, None, "NULL_PATTERN"		

		if new_match_type not in ["LIKE", "EXACT"]:
			return False, None, "INVALID_TYPE"

		# Check if pattern already exists for ANY merchant:
		exists, idx = self.merchant_rule_exists(pattern=new_pattern)
		if exists:
			return False, None, "REPEAT_PATTERN"

		conn, cursor = _connect(self.db)

		cursor.execute("""
		UPDATE merchant_rules
		SET merchant_id = ?,
			pattern = ?,
			match_type = ?
		WHERE id = ?
		""", (new_merchant_id, new_pattern, new_match_type, rule_id,))

		conn.commit()
		conn.close()

		#Verify the change was applied:
		exists, idx = self.merchant_rule_exists(rule_id, new_merchant_id, new_pattern, new_match_type)

		if not exists:
			return False, None, "ERROR"
		else:
			return exists, idx, "SUCCESS"

	def delete_merchant_rule(self, _id):

		#print(f"[DEBUG] | FUNC: Delete | input: {_id}")

		#Check for valid _id type:
		if type(_id) is not int:
			return False, None, "INVALID_ID"

		#verify it exists
		exists, idx = self.merchant_rule_exists(rule_id=_id)
		
		if not exists:
			#print(f"[-] ERROR: merchant rule '{_id}' does not exist, cannot delete.")
			return False, None, "INVALID_ID" 

		conn, cursor = _connect(self.db)

		cursor.execute("""
		DELETE FROM merchant_rules
		WHERE id = ?
		""", (_id,))

		conn.commit()
		conn.close()

		#Verify it was deleted:
		exists, idx = self.merchant_rule_exists(rule_id=_id)
		if exists:
			#print(f"[-] ERROR: Unable to delete merchant rule.")
			return True, idx, "ERROR"
		else:
			return False, None, "SUCCESS" 

# === Assign Merchants to Transactions ===
	def update_merchants(self, refresh_all : bool | None = False):
		#Use the patterns in mercahnt_rules to assign merchant ids
		conn = sqlite3.connect(self.db)
		cursor = conn.cursor()
		cursor.execute("PRAGMA foreign_keys = ON;")		

		if refresh_all:
			cursor.execute("""
			UPDATE transactions
			SET merchant_id = NULL
			""")
			conn.commit()


		#Get all Rules:

		cursor.execute("""
			SELECT merchant_id, pattern, match_type
			FROM merchant_rules
		""")

		rules = cursor.fetchall()

		for rule in rules:
			merchant_id = rule[0] #Get merchant_id for rule
			pattern = rule[1] #Get pattern for rule
			match_type = rule[2] #Get Match Type

			#Handle match_type
			if match_type == "LIKE":
				comp_val = "LIKE"
				parameters = [merchant_id, f"%{pattern}%",f"%{pattern}%"]

			elif match_type == "EXACT":
				comp_val = "="
				parameters = [merchant_id, pattern, pattern]
			else:
				print("[-] Error in set_merchants(), comp_val NULL")
				sys.exit(1)

			conditions = f"""
			UPDATE transactions
			SET merchant_id = ?
			WHERE description1 {comp_val} ?
			OR description2 {comp_val} ?
			"""
			cursor.execute(conditions, parameters)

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
		merchant_id: int | None = None,
		category: str | None = None
		):

		query = """
		SELECT account_type, transaction_date, description1, description2, amount_cad, amount_usd
		FROM transactions
		"""
		conditions = []
		params = []

		#Add others:
		if account_type:
			conditions.append("account_type = ?")
			params.append(account_type)
		
		#TODO: fix this/make useful
		if transaction_type:
			pass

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
			conditions.append("transaction_date >= ?")
			params.append(start_date)

		if end_date:
			conditions.append("transaction_date <= ?")
			params.append(end_date)

		if text:
			conditions.append("(description1 LIKE ? OR description2 LIKE ?)")
			params.append(f"%{text}%")
			params.append(f"%{text}%")

		if merchant_id:
			conditions.append("merchant_id = ?")
			params.append(merchant_id)

		if conditions:
			query += " WHERE " + " AND ".join(conditions)
		query += " ORDER BY transaction_date"

		print("==== SQL QUERY =====")
		print(query)
		print(params)
		print("====================")

		conn = sqlite3.connect(self.db) #connect to db
		cursor = conn.cursor() #create a cursor
		cursor.execute(query, params) #run query
		rows = cursor.fetchall() #get results
		return rows

	def import_transactions(self, file=None):

		if file:
			#print(f"[DEBUG] Importing from file path: {file}")
			statement = file
		else:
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

def _connect(db):

	#Connect to database. If it does not exist, it creates one:
	conn = sqlite3.connect(db)
	cursor = conn.cursor() #define cursor
	#Enable FOREGIN KEYS
	cursor.execute("PRAGMA foreign_keys = ON;")

	return conn, cursor