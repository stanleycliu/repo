import pandas as pd
import database.base_database
import database.pg_database as pg

if __name__ == "__main__":
    db= pg.PostgresDatabase()
 
    # Connect to the database
     # Connect to the database
    db.connect()

    # Example of running SQL query
    tbl="dbo.entity"
    result = db.run_sql(f"SELECT * FROM  {tbl}")
    print("SQL Query Result:", result)
