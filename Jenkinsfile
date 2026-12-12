// Weekly QA metrics pipeline: tests the metric code, builds the weekly quality report and charts,
// and (optionally) acts as a quality gate that fails when a measure is RED.
pipeline {
    agent any

    parameters {
        string(name: 'AS_OF', defaultValue: '2026-11-30', description: 'Report date (YYYY-MM-DD)')
        choice(name: 'FAIL_ON', choices: ['none', 'red', 'amber'], description: 'Fail the build at this status')
        booleanParam(name: 'FROM_JIRA', defaultValue: false, description: 'Pull defects from Jira instead of the CSV')
    }

    triggers {
        cron('H 7 * * 1')   // every Monday morning
    }

    environment {
        JIRA_URL = credentials('jira-url')            // configure in Jenkins > Credentials
        JIRA_EMAIL = credentials('jira-email')
        JIRA_API_TOKEN = credentials('jira-api-token')
    }

    stages {
        stage('Set up Python') {
            steps {
                sh 'python3 -m venv .venv && . .venv/bin/activate && pip install -q -r requirements.txt'
            }
        }
        stage('Test metric calculations') {
            steps {
                sh '. .venv/bin/activate && mkdir -p reports && pytest --junitxml=reports/pytest.xml'
            }
        }
        stage('Export from Jira') {
            when { expression { params.FROM_JIRA } }
            steps {
                sh '''. .venv/bin/activate && python -c "
from qametrics.jira_client import fetch_defects
df = fetch_defects('project = APM AND issuetype = Bug')
df.to_csv('data/jira_defects_export.csv', index=False)"'''
            }
        }
        stage('Build weekly quality report') {
            steps {
                sh ". .venv/bin/activate && python -m qametrics.cli --as-of ${params.AS_OF} --out reports --fail-on ${params.FAIL_ON}"
            }
        }
    }

    post {
        always {
            junit allowEmptyResults: true, testResults: 'reports/pytest.xml'
            archiveArtifacts allowEmptyArchive: true, artifacts: 'reports/**'
        }
    }
}
