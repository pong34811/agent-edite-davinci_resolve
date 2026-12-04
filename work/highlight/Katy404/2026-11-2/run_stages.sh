cd D:/agent-edite-davinci_resolve/scripts/highlight
export HIGHLIGHT_JOB="D:/agent-edite-davinci_resolve/work/highlight/Katy404/2026-11-2/job.json" PYTHONIOENCODING=utf-8
W=D:/agent-edite-davinci_resolve/work/highlight/Katy404/2026-11-2
py -3.13 pipeline.py features > $W/features.log 2>&1 && py -3.13 pipeline.py shortlist > $W/shortlist.log 2>&1 && py -3.13 pipeline.py fulltext > $W/fulltext.log 2>&1 && py -3.13 pipeline.py readpacks > $W/readpacks.log 2>&1 && py -3.13 pipeline.py status
