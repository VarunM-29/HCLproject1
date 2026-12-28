-- =============================================================================
-- Project 28: Website Traffic and User Behaviour Analysis
-- Script    : 06_plsql_validation.sql
-- Target    : Oracle Database 19c / 21c / 23c
-- Purpose   : Automated PL/SQL reconciliation & data-quality assertion package
--             writing results to etl_audit_log.
-- =============================================================================

CREATE OR REPLACE PROCEDURE prc_reconcile_traffic_metrics AS
    v_event_cnt       NUMBER;
    v_session_cnt     NUMBER;
    v_sum_ev_in_sess  NUMBER;
    v_bad_bounces     NUMBER;
    v_s1              NUMBER;
    v_s2              NUMBER;
    v_s3              NUMBER;
    v_s4              NUMBER;
    v_s5              NUMBER;
    v_neg_load        NUMBER;
    v_bad_scroll      NUMBER;
    v_bot_events      NUMBER;
BEGIN
    -- Clear previous run logs if desired (comment out to retain history)
    -- DELETE FROM etl_audit_log;

    SELECT COUNT(*) INTO v_event_cnt FROM fact_web_events;
    SELECT COUNT(*), NVL(SUM(event_count), 0)
      INTO v_session_cnt, v_sum_ev_in_sess
      FROM fact_sessions;

    -- Check 1: Event conservation across fact_web_events and fact_sessions
    INSERT INTO etl_audit_log (check_name, metric_value, expected_rule, status, notes)
    VALUES (
        'event_count_conservation',
        TO_CHAR(v_event_cnt) || ' vs ' || TO_CHAR(v_sum_ev_in_sess),
        'fact_web_events COUNT(*) = SUM(fact_sessions.event_count)',
        CASE WHEN v_event_cnt = v_sum_ev_in_sess THEN 'PASS' ELSE 'FAIL' END,
        'Ensures zero orphaned or duplicated events during sessionisation.'
    );

    -- Check 2: Bounce definition consistency (is_bounce = 1 iff event_count = 1)
    SELECT COUNT(*) INTO v_bad_bounces
      FROM fact_sessions
     WHERE (event_count = 1 AND is_bounce <> 1)
        OR (event_count > 1 AND is_bounce <> 0);

    INSERT INTO etl_audit_log (check_name, metric_value, expected_rule, status, notes)
    VALUES (
        'bounce_flag_consistency',
        TO_CHAR(v_bad_bounces),
        '0 rows violating (event_count = 1 <-> is_bounce = 1)',
        CASE WHEN v_bad_bounces = 0 THEN 'PASS' ELSE 'FAIL' END,
        'Validates classic single-page bounce logic.'
    );

    -- Check 3: Funnel monotonicity (S1 >= S2 >= S3 >= S4 >= S5)
    SELECT COUNT(*), SUM(reached_product), SUM(reached_pricing_cart),
           SUM(reached_checkout), SUM(is_converted)
      INTO v_s1, v_s2, v_s3, v_s4, v_s5
      FROM fact_sessions
     WHERE is_bot = 0;

    INSERT INTO etl_audit_log (check_name, metric_value, expected_rule, status, notes)
    VALUES (
        'funnel_monotonicity',
        v_s1 || ' >= ' || v_s2 || ' >= ' || v_s3 || ' >= ' || v_s4 || ' >= ' || v_s5,
        'Monotonically non-increasing human funnel counts',
        CASE WHEN v_s1 >= v_s2 AND v_s2 >= v_s3 AND v_s3 >= v_s4 AND v_s4 >= v_s5
             THEN 'PASS' ELSE 'FAIL' END,
        'Checks downstream funnel reach does not exceed upstream counts.'
    );

    -- Check 4: Numeric validity bounds (page_load_ms & scroll_depth_pct)
    SELECT COUNT(*) INTO v_neg_load FROM fact_web_events WHERE page_load_ms <= 0;
    SELECT COUNT(*) INTO v_bad_scroll FROM fact_web_events WHERE scroll_depth_pct NOT BETWEEN 0 AND 100;

    INSERT INTO etl_audit_log (check_name, metric_value, expected_rule, status, notes)
    VALUES (
        'numeric_domain_bounds',
        'bad_load=' || v_neg_load || ', bad_scroll=' || v_bad_scroll,
        '0 out-of-bounds latency or scroll values',
        CASE WHEN v_neg_load = 0 AND v_bad_scroll = 0 THEN 'PASS' ELSE 'FAIL' END,
        'Confirms cleaning rules enforced positive latency and [0,100] scroll.'
    );

    -- Check 5: Bot traffic isolated
    SELECT COUNT(*) INTO v_bot_events FROM fact_web_events WHERE is_bot = 1;
    INSERT INTO etl_audit_log (check_name, metric_value, expected_rule, status, notes)
    VALUES (
        'bot_isolation_audit',
        TO_CHAR(v_bot_events) || ' bot events',
        'bot_events >= 0 and flagged with reason',
        CASE WHEN v_bot_events > 0 THEN 'PASS' ELSE 'WARN' END,
        'Verifies bot detection rules executed on clickstream.'
    );

    COMMIT;
    DBMS_OUTPUT.PUT_LINE('Reconciliation complete. Sessions=' || v_session_cnt || ', Events=' || v_event_cnt);
END prc_reconcile_traffic_metrics;
/

-- Usage:
-- SET SERVEROUTPUT ON;
-- EXEC prc_reconcile_traffic_metrics;
-- SELECT * FROM etl_audit_log ORDER BY audit_id DESC;
