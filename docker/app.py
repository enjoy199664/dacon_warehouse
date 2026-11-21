from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
from datetime import date as Date 
import joblib
import pandas as pd
import numpy as np
from xgb_feature_store_for_docker import xgb_derived
import logging

# 에러 로깅
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("warehouse_api")

# 예측 모델
try:
    model = joblib.load("docker_model_xgb.pkl")
except Exception:
    logger.exception("모델 로드 실패")
    raise

# fastapi
app = FastAPI(title="스마트 창고: 현재 시간으로 부터 30분 이후, 평균 출고 딜레이 예측 모델")

class WarehouseInput(BaseModel):
    robot_idle: int = Field(..., ge=0, description="대기 중인 로봇 수")
    robot_charging: int = Field(..., ge=0, description="충전 중인 로봇 수")
    pack_station_count: int = Field(..., ge=0, description="포장 작업대 수")
    congestion_score: float = Field(..., ge=0, le=100, description="창고 혼잡도 점수 (0~100)")
    max_zone_density: float = Field(..., ge=0, le=1, description="가장 붐비는 구역의 밀집도 (0~1)")
    pack_utilization: float = Field(..., ge=0, le=1, description="포장대 가동률 (0~1)")
    low_battery_ratio: float = Field(..., ge=0, le=1, description="배터리 부족 로봇 비율 (0~1)")
    robot_active: int = Field(..., ge=0, description="작업 중인 로봇 수")
    order_inflow_15m: int = Field(..., ge=0, description="최근 15분 주문 수")
    robot_utilization: float = Field(..., ge=0, le=1, description="로봇 가동률 (0~1)")
    shift_hour: int = Field(..., ge=0, le=23, description="근무 시간대 (0~23)")


@app.post("/predict")
def predict(item: WarehouseInput):
    try: 

     data = pd.DataFrame([item.model_dump()])
    
     derived = xgb_derived(data)[model.feature_names_in_]

     predicted = model.predict(derived)

     return {"현재 창고의 30분 이후 평균 출고 딜레이": float(predicted[0])}
    
    except Exception:
        logger.exception("예측 실패 | 입력: %s", item.model_dump())
        raise HTTPException(status_code=500, detail="예측 중 오류가 발생했습니다")

