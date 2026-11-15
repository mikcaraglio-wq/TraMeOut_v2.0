import pandas as pd
import sqlite3
import sqlalchemy
import json
 

def get_conn (PATH = "TraMeOut.db"):
	conn = sqlite3.connect(PATH)
	conn.row_factory = sqlite3.Row # behave like a dict
	conn.execute ("PRAGMA foreign_keys = ON")
	return conn


conn = get_conn()


df = pd.read_sql_query("SELECT * FROM athletes",conn)

print (df.head())


df2 = pd.read_sql_query("SELECT * FROM activities WHERE athlete_id = 1",conn)
print (df2.head())


df3 = pd.read_sql_query("SELECT * FROM activity_details WHERE activity_id < 186 AND activity_id > 183",conn)
print (df3.head())


df4 = pd.read_sql_query("SELECT * FROM activity_raw WHERE activity_id < 186 AND activity_id > 183",conn)
print (df4.head())

sample_dict = json.loads(df4["samples"].iloc[0])

print (sample_dict.keys())
