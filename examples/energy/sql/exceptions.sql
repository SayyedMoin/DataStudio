SELECT day_utc, meter_id, segment, status, missing_slots, signed_gap_kwh, abs_gap_gbp
FROM daily JOIN meters USING (meter_id)
WHERE status <> 'OK'
ORDER BY missing_slots DESC, abs_gap_gbp DESC, day_utc, meter_id;
