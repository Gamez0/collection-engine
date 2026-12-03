# 수집 엔진

공개 금융 데이터 수집 엔진 v0.1. Walking Skeleton + Vertical Slice + Iterative Development. 자동 개발 루프는 사용하지 않는다.

## 실행
Python 3.10+ (표준 라이브러리만 사용).

```sh
python3 -m unittest discover -s tests -v
python3 main.py
```

DGS10은 미국 10년물 국채 일별 수익률이다. [원천](https://fred.stlouisfed.org/series/DGS10), [CSV](https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS10). API 키 없는 공개 CSV 경로를 사용한다. 실시간 금리가 아니며 관측일과 조회시각은 다르다. 결측값은 건너뛴다. 7일 경과 기준은 잠정적인 오류 방지 상한이지 최신 거래일 검증이 아니다.

## 산출물 및 소비 계약
- `data/latest.json`: 마지막 성공 관측값. value는 % 단위, observation_date, retrieved_at(UTC), 출처 및 빈도 포함.
- `data/status.json`: 마지막 수집 시도 상태와 재시도 기록. 실패 시 기존 latest를 덮어쓰지 않는다.
- 소비자는 두 파일을 동일한 커밋에서 읽고 성공 상태, 조회시각 일치, 기준일 및 발표 일정을 검증한다. 실패하거나 오래된 데이터는 신규 관측값으로 사용하지 않는다.

## GitHub Actions
main 코드 변경, 수동 실행, 평일 07:40 KST 예약(UTC 전일 22:40). 실행 결과를 main에 커밋한다. Actions 및 contents:write 허용 필요. 스케줄 지연 가능. 실패 시 status를 저장하고 job을 실패로 표시한다. 공개 저장소에는 계좌 정보, 보유 종목, 비밀키 또는 비공개 투자 자료를 저장하지 않는다.

## v0.1 완료 기준
1. 실제 CSV 수집
2. 관측값·출처·조회시각 JSON 저장
3. GitHub Actions 성공 및 main에 실제 결과 기록
4. 정기 연구 작업에서 두 JSON 실제 읽기
5. 해당 데이터를 보고서에 반영

## 다음
v0.2 필수 시장 지표 → v0.3 최신성·대체 공급원·알림 → v0.4 자산 시세 → v0.5 기업 데이터 → v0.6 시계열·백테스트. 실제 사용 결과에 따라 조정한다.
