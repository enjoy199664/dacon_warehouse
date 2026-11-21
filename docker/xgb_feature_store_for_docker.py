import pandas as pd
import numpy as np

def xgb_derived(df): 

    df = df.copy()

    df['congested_plenty_robots_standing_by'] = df['robot_idle'] * df['congestion_score']
    df['many_robots_about_to_off'] = df['robot_active'] * df['low_battery_ratio']
    df['congested_but_batteries_low'] = df['congestion_score'] * df['low_battery_ratio']
    df['unable_to_manage_orders'] = df['pack_station_count'] / (df['order_inflow_15m'] + 1)
    df['work_optimized'] = df['robot_utilization'] * df['pack_station_count'] * df['max_zone_density']
    df['congestion_score_and_density_ratio'] = df['congestion_score'] / df['max_zone_density']

    df['fourier_shift_hour_sin'] = np.sin(2 * np.pi * df['shift_hour'] / 24)
    df['fourier_shift_hour_cos'] = np.cos(2 * np.pi * df['shift_hour'] / 24)


   
    return df.replace([np.inf, -np.inf], np.nan)


