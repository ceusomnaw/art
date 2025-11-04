from passlib.context import CryptContext

# bcrypt 알고리즘을 사용하는 컨텍스트 생성
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

while True:
    password_to_hash = input("해시할 비밀번호를 입력하세요 (종료하려면 exit 입력): ")
    if password_to_hash.lower() == 'exit':
        break
    
    hashed_password = pwd_context.hash(password_to_hash)
    
    print("\n--- 결과 ---")
    print(f"입력한 비밀번호: {password_to_hash}")
    print(f"해시된 비밀번호: {hashed_password}")
    print("------------\n")
