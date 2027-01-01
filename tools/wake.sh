#!/bin/bash
# GitHub often skips timers. Every run therefore also starts any other update that is late, so one timer that works is enough.
R="https://api.github.com/repos/$GITHUB_REPOSITORY/actions/workflows"; H="Authorization: Bearer $GH_TOKEN"
for w in sg:30 status:38 cyber:50 data:55 news:55 dengue:350 anime:200 draws:900 more:260 pets:40 maps:1560 world:35 air:190 apt:11000 orbit:200 places:9000; do
  n=${w%%:*}; m=${w##*:}
  t=$(curl -sS -H "$H" "$R/$n.yml/runs?per_page=1" | python3 -c 'import json,sys,datetime as d
r=json.load(sys.stdin).get("workflow_runs") or [{"created_at":"2020-01-01T00:00:00Z"}]
print(int((d.datetime.now(d.timezone.utc)-d.datetime.fromisoformat(r[0]["created_at"].replace("Z","+00:00"))).total_seconds()//60))') || continue
  echo "$n last ran $t min ago"
  [ "$t" -ge "$m" ] && curl -sS -o /dev/null -w "started $n %{http_code}\n" -X POST -H "$H" "$R/$n.yml/dispatches" -d '{"ref":"main"}'
done; true
