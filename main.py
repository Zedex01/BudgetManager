import sys, platform, sqlite3, hashlib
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
		
		self._init_db()

		results = self._import_transactions()
		print(results)

		print("[+] Setup Complete")


	# ==== DATABASE ====
	def _init_db(self):

		#Setup db:
		self.db = Path(self.root) / "data.db"

		#Connect to database. If it does not exist, it creates one:
		conn = sqlite3.connect(self.db)
		cursor = conn.cursor() #define cursor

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
		    amount_usd REAL
		)
		""")

		conn.commit() #Commit Changes to db
		conn.close() #Close database

	def _read_transactions(self):
		conn = sqlite3.connect(self.db) #connect to db
		cursor = conn.cursor() #ref to db

		cursor.execute("SELECT * FROM transactions")
		rows = cursor.fetchall()

		for row in rows:
			print(row)


	def _import_transactions(self):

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
					row["Transaction Date"],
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
