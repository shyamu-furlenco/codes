"""Log the July-trained churn_90d v1-90d month-by-month test to its own MLflow experiment: one run per test group, rule = skip already called, 10%."""
import os, json, subprocess, mlflow, pandas as pd
os.environ['DATABRICKS_HOST']='https://dbc-c35c1c4c-58ed.cloud.databricks.com'
os.environ['DATABRICKS_TOKEN']=os.environ.get('DATABRICKS_TOKEN') or subprocess.run(["security","find-generic-password","-s","databricks-mcp","-a",os.environ.get("KEYCHAIN_ACCOUNT",""),"-w"],capture_output=True,text=True).stdout.strip()
mlflow.set_tracking_uri('databricks')
EXP=os.environ.get('MONTH_TEST_EXPERIMENT','/Users/shyamu.yadav@furlenco.com/churn modeling/churn_90d/churn_90d_month_test_experiment')  # change after the folder moves
mlflow.set_experiment(EXP)
R=pd.read_csv('imp/months_eval_10.csv')
for i,g in enumerate(R.group.unique()):
    r=R[R.group==g].set_index('rule'); s=r.loc['skip']
    with mlflow.start_run(run_name=f"{i+1}. {g} ({s.status})"):
        mlflow.set_tags({'test_group':g,'status':s.status,'model_version':'v1-90d','frozen':'2026-12-21'})
        mlflow.log_params({'train':'July 2026 joiners (final labels)' if g!='July' else 'July, 4-fold out-of-fold','test_group':g,'status':s.status,
            'model':'gradient boosting','features':59,'checkpoints':'15,30,45,60,75','call_share_pct':10,'call_rule':'skip anyone already called','data_end':'2026-12-17'})
        m={'1_pr_auc':s.pr_auc_checkpoint_mean,'2_precision_pct':s.precision_pct,'3_recall_pct':s.recall_pct,'4_customers_called':s.customers_called,'5_calls':s.calls,
           '6_caught':s.caught,'7_caught_30plus_days_early':s.caught_30plus,'8_caught_45plus_days_early':s.caught_45plus,'9_median_days_early':s.median_days_early,
           '10_churners':s.churners,'11_joined':s.joined,'12_calls_if_every_checkpoint':r.loc['every','calls'],'13_caught_if_refill':r.loc['refill','caught'],
           '14_precision_pct_if_refill':r.loc['refill','precision_pct']}
        mlflow.log_metrics({k:float(v) for k,v in m.items() if pd.notna(v)})
        mlflow.log_artifact('imp/months_eval_10.csv'); mlflow.log_artifact('frozen/MANIFEST.json')
        print('logged',g)
print('experiment id', mlflow.get_experiment_by_name(EXP).experiment_id)
