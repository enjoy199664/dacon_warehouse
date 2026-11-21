# 스마트 물류창고 출고 지연 예측 (Dacon)

> 현재 시점의 창고 상태를 입력하면 **30분 뒤 평균 출고 지연 시간(분)** 을 예측하는 모델과 API

| 항목 | 내용 |
|---|---|
| 기간 | 6일 |
| 최종 순위 | 209위 |
| 최종 MAE (제출용 test, 단일 XGB) | **10.25** |
| 최종 모델 | XGBoost (스태킹 모델과 비교 후 선택) |
| 배포 | FastAPI + Docker, Render |

---

## 🔗 API 체험 (FastAPI)

- **[Render API 문서 바로가기](https://dacon-warehouse.onrender.com/docs)**
- 무료(free) 계정으로 배포했기 때문에, **처음 접속 시 서버가 깨어나는 데 약 1분 정도 걸릴 수 있습니다.**
- Docker 이미지 구축 과정과 Dockerfile은 `docker` 폴더를 참고해 주세요.
- 입력 변수 설명은 API 문서 페이지 맨 아래 `WarehouseInput` 항목에서 볼 수 있습니다.

**예시 입력**

```json
{
  "robot_idle": 12,
  "robot_charging": 5,
  "pack_station_count": 8,
  "congestion_score": 62.5,
  "max_zone_density": 0.71,
  "pack_utilization": 0.83,
  "low_battery_ratio": 0.15,
  "robot_active": 40,
  "order_inflow_15m": 210,
  "robot_utilization": 0.7,
  "shift_hour": 14
}
```

---

##  데이터

- Dacon 스마트 물류창고 출고 지연 예측 데이터: [링크](https://dacon.io/competitions/official/236696/data)
- 구성: `train` 250,000행 (창고 250개, 시나리오 10,000개 × 25행), `test` 50,000행, `layout_info` 300행 (창고별 구조 정보)
- 한 시나리오는 창고의 6시간 운영 기록이며, 한 행은 15분 간격으로 기록한 창고 상태입니다.
- 타깃(`avg_delay_minutes_next_30m`)은 해당 시점으로부터 30분 뒤의 평균 출고 지연 시간(분)입니다. 즉 현재 상태를 보고 30분 뒤 지연을 맞히는 문제입니다.

---

##  데이터 변수

식별자 3개(`ID`, `layout_id`, `scenario_id`)와 타깃을 제외하고, `train` 변수 약 90개와 `layout_info` 변수 14개가 예측 후보입니다. 이 중 최종 API 모델의 입력 변수는 아래 11개입니다.

| 변수 | 설명 |
|---|---|
| `robot_idle` | 대기 중인 로봇 수 |
| `robot_active` | 작업 중인 로봇 수 |
| `robot_charging` | 충전 중인 로봇 수 |
| `robot_utilization` | 로봇 가동률 (작업 중인 로봇 ÷ 전체 로봇, 0~1) |
| `low_battery_ratio` | 배터리 부족 로봇 비율 (0~1) |
| `congestion_score` | 창고 혼잡도 점수 (0~100) |
| `max_zone_density` | 가장 붐비는 구역의 밀집도 (0~1) |
| `pack_station_count` | 포장 작업대 수 (창고별 고정, `layout_info`) |
| `pack_utilization` | 포장대 가동률 (0~1, 높을수록 포장대가 꽉 참) |
| `order_inflow_15m` | 최근 15분 동안 들어온 주문 수 |
| `shift_hour` | 근무 시간대 (0~23시) |

**그 외 90여 개**는 변수명 기준으로 아래와 같이 구성됩니다.
- 주문 특성: `urgent_order_ratio`, `heavy_item_ratio`, `sku_concentration` 등
- 배터리·충전: `battery_mean`, `battery_std`, `charge_queue_length` 등
- 안전·장애: `near_collision_15m`, `fault_count_15m`, `blocked_path_15m` 등
- 환경·설비: `external_temp_c`, `humidity_pct`, `wifi_signal_db` 등
- 창고 구조(`layout_info`): `layout_type`, `floor_area_sqm`, `robot_total` 등

---

## 🔍 분석 흐름

노트북 파일 안에 EDA → 변수 선정 → 파생변수 생성 → 모델 구현 과정이 모두 담겨 있습니다.

1. **EDA (`00`, `02`)**: 결측치, 타깃 분포, 이상치 패턴 확인
2. **모델별 예측 변수 선정 (`01`, `03`, `04`)**: 릿지, 랜덤 포레스트, XGB가 각각 사용할 변수를 따로 선정. EDA에서 통계적으로 두드러진 변수가 검증 데이터 기반 선정 결과(permutation importance, RFE)에서도 중요하게 나오는지 대조.
3. **베이스라인 튜닝 (`05`)**: 파생변수 생성 전, 모델별 하이퍼파라미터를 Optuna로 튜닝.
4. **모델별 파생변수 생성 (`06`~`08`)**: 모델마다 별도의 파생변수를 구축.
5. **스태킹 모델 구현 (`09`)**: 세 모델을 합친 스태킹 모델을 만들고, 단일 XGB와 비교.
6. **API용 XGB 모델 별도 구축 (`10`)**: 실시간 API는 입력이 1행뿐이라 과거 값을 참고하는 파생변수(lag, 시나리오 집계 등)를 모두 제외. 입력 변수 11개와 파생변수 8개, 총 19개 변수를 사용.

---

## 📊 결과

### 최종 선정 예측 변수 (파생변수 미포함)

- **랜덤 포레스트 (13개)**: `robot_idle`, `max_zone_density`, `congestion_score`, `pack_station_count`, `order_inflow_15m`, `pack_utilization`, `sku_concentration`, `battery_mean`, `robot_charging`, `robot_active`, `manual_override_ratio`, `battery_std`, `unique_sku_15m`
- **릿지 (11개)**: `pack_station_count`, `max_zone_density`, `battery_mean`, `battery_std`, `robot_charging`, `low_battery_ratio`, `robot_idle`, `congestion_score`, `layout_compactness`, `floor_area_sqm`, `zone_dispersion`
- **XGB (11개)**: `robot_idle`, `congestion_score`, `max_zone_density`, `robot_charging`, `pack_station_count`, `pack_utilization`, `low_battery_ratio`, `robot_active`, `order_inflow_15m`, `robot_utilization`, `shift_hour`

### 모델 성능 (MAE, 낮을수록 좋음)

**기준선**: Dacon 제공 베이스라인 (LightGBM, 전체 변수 약 90개 사용, 일반 KFold): **9.2405**

| 모델 | 파생변수 생성 전 (CV) | 파생변수 생성 후 (CV) | 과적합 정도 (train과 val MAE 차이) |
|---|---|---|---|
| 릿지 | 11.81 | 11.43 (변수 19개) | 0.01 |
| 랜덤 포레스트 | 9.89 | 9.46 (변수 약 30개) | 1.11 |
| XGB | 9.21 | **8.87** (변수 약 30개) | 0.67 |

※ 위 CV 점수는 모두 시나리오 단위로 묶어서 나누는 GroupKFold 기준입니다.

### 제출용 test 데이터 MAE

| 모델 | MAE |
|---|---|
| 스태킹 모델 (릿지 + 랜덤 포레스트 + XGB) | 11.066 |
| **단일 XGB 모델 (최종 선택)** | **10.25** |

---

##  한계점

1. **스태킹 성능이 단일 XGB보다 낮았습니다.** 스태킹 모델은 11.066, 단일 XGB는 10.25였습니다. 릿지와 랜덤 포레스트의 성능이 XGB보다 떨어지다 보니, 메타모델이 XGB 예측값에 큰 가중치를 주고 나머지 두 모델의 예측값은 오히려 노이즈로 작동한 것으로 보입니다.
2. **CV 점수와 제출 점수 사이에 격차가 있습니다.** XGB의 CV MAE는 8.87이었지만 test 제출 점수는 10.25였습니다. 학습 데이터와 test 데이터의 분포를 Anderson-Darling 검정으로 비교한 결과(변수별 각 10,000건 샘플, 37개 변수), 29개 변수에서 p < 0.001로 분포 차이가 확인되었습니다. 이 중에는 `order_inflow_15m`, `robot_active`, `robot_charging`처럼 모델이 실제로 사용하는 변수도 포함되어 있어, 분포 차이가 점수 격차의 원인일 가능성이 있습니다. 다만 이를 직접 검증하지는 않았습니다.
3. **모델마다 변수를 다르게 구성해서 구현 시간이 길어졌습니다.** 파생변수 생성, 성능 검증, 하이퍼파라미터 선택, 파생변수 생성을 위한 EDA 등에 시간이 많이 들었지만, 스태킹 성능은 기대에 못 미쳤습니다.
4. **EDA 중심 접근의 효율성에 의문이 남았습니다.** 파생변수 생성을 위한 EDA가 도움이 된 경우도 있었지만(아래 '배운 점' 참고), 파생변수를 미리 넉넉하게 만들어 두고 샘플링으로 추가/제거할 변수를 고르는 방식이 최종 모델 구현에는 더 효율적이었을 것 같습니다.
5. **트리 모델에서 변수 선택 속도가 느렸습니다.** 노이즈 변수를 제거하려고 `mlxtend`의 `SequentialFeatureSelector`를 사용했는데, 릿지에서는 유용했지만 트리 모델에서는 교차검증 때문에 시간이 크게 늘어났습니다. 데이터 샘플링과 모델 파라미터(트리 개수 등)가 학습 시간에 큰 영향을 준다는 점을 배웠습니다.

---

##  배운 점

1. **타깃과의 관계가 두드러진 변수는 모델에서도 중요했습니다.** GLM, 상관계수 검정, 비선형 관계 확인, IQR 이상치 데이터와 정상 데이터 비교 등에서 타깃과 관계가 뚜렷하던 변수들은 대부분 단일 예측력도 높았고, 이 변수들로 만든 파생변수도 성능 향상에 도움이 되었습니다.
2. **변수 선별은 시간을 줄여 줍니다.** 원본 변수는 90개가 넘지만 실제 모델이 쓰는 변수는 15개 안팎입니다. 검증 데이터 기반 permutation importance, RFE, 통계 검정으로 예측 변수만 추리는 과정이 모델 구현 시간을 줄이는 데 도움이 되었습니다.
