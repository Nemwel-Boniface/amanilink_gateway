run:
	python3 -m uvicorn app.main:app --reload
# Reset the users table (Useful for re-testing registration)
del_records:
	@echo "Cleaning up user records..."
	PGPASSWORD=root psql -h localhost -U nemwel -d amanilink -c "TRUNCATE TABLE users CASCADE;"
	@echo "Database wiped successfully."