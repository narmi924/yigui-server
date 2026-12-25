from db import Base, engine

def create_tables():
    print("正在创建 user_characters 数据表（如果不存在）...")
    try:
        Base.metadata.create_all(bind=engine)
        print("数据表检查/创建完成。")
    except Exception as e:
        print(f"创建数据表时发生错误: {e}")

if __name__ == "__main__":
    create_tables()
