# 1. 测试 MySQL (需要先安装 asyncmy, 这里用 pymysql 代替，更简单)
import pymysql
try:
    conn = pymysql.connect(host='127.0.0.1', port=3306, user='root', password='123456', database='kinit')
    print("✅ MySQL 连接成功")
    conn.close()
except Exception as e:
    print("❌ MySQL 连接失败:", e)

# 2. 测试 Redis
import redis
try:
    r = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)
    r.ping()
    print("✅ Redis 连接成功")
except Exception as e:
    print("❌ Redis 连接失败:", e)

# 3. 测试 MongoDB
from pymongo import MongoClient
try:
    client = MongoClient('mongodb://localhost:27017/')
    client.admin.command('ping')
    print("✅ MongoDB 连接成功")
except Exception as e:
    print("❌ MongoDB 连接失败:", e)