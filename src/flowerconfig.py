from dotenv import dotenv_values
config = dotenv_values(".env")

port = 5555
max_tasks = 1000
auto_refresh = True
db = 'flowerDb.db' # SQLite database will create 

basic_auth = [f'admin:{config["CELERY_FLOWER_PASSWORD"]}']
