@echo off
chcp 65001 >nul
echo gachimabuild      서버에 새 코드 반영 (git pull + 빌드 + 재시작)
echo gachimatest       웹 테스트 시작 (뒤에서 2~4분)
echo gachimatestlog    테스트 결과
echo gachimaweb [시작 끝]  수집 없이 웹용 파일 다시 만들기 (기본 7일 전~4일 뒤)
echo gachimalog [줄 수]   최근 수집 로그
echo gachimastatus     서버 상태
echo gachimarun 명령    서버 저장소 폴더에서 명령 실행
echo gachimassh        서버 접속
