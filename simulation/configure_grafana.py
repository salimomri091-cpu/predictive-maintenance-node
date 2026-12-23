"""Generate the visual layout of the existing Grafana dashboard."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "server/grafana/dashboards/noeud.json"
BACKUP = ROOT / "simulation/noeud-avant-refonte.json"
DS = {"type": "influxdb", "uid": "influxdb"}
COLORS = {"rms_x": "#5794F2", "f_dom_x": "#8F7AE5", "temperature_c": "#FF9830",
          "humidity_pct": "#2DB5A3", "distance_cm": "#B877D9", "score": "#4CC9B0"}
MAPPINGS = [{"type": "value", "options": {
    "0": {"text": "Normal", "color": "#56A64B"},
    "1": {"text": "Désalignement", "color": "#FF9830"},
    "2": {"text": "Balourd", "color": "#B877D9"},
    "3": {"text": "Alerte procédé", "color": "#F2495C"}}}]


def query(field, mode="series"):
    q = ('from(bucket: "vibration")\n'
         '  |> range(start: v.timeRangeStart, stop: v.timeRangeStop)\n'
         '  |> filter(fn: (r) => r._measurement == "telemetry" and exists r.source'
         ' and r.source == "__SOURCE__" and r._field == "' + field + '")\n')
    if mode == "last":
        return q + "  |> last()"
    if mode == "state":
        return q + '  |> sort(columns: ["_time"])'
    return q + "  |> aggregateWindow(every: v.windowPeriod, fn: mean, createEmpty: false)"


def base(i, title, kind, pos):
    x,y,w,h = pos
    return {"id": i, "title": title, "type": kind, "gridPos": {"x":x,"y":y,"w":w,"h":h}}


def target(field, mode):
    return [{"refId":"A", "datasource":DS, "query":query(field, mode)}]


def fixed(color):
    return {"mode":"fixed", "fixedColor":color}


def stat(i, title, field, unit, pos, description):
    p = base(i, title, "stat", pos)
    defaults = {"unit":unit}
    if field == "state_code":
        defaults["mappings"] = MAPPINGS
    else:
        defaults["color"] = fixed(COLORS[field])
        defaults["decimals"] = 1
    p.update(datasource=DS, description=description, targets=target(field,"last" if field=="state_code" else "series"),
             fieldConfig={"defaults":defaults,"overrides":[]},
             options={"reduceOptions":{"calcs":["lastNotNull"],"fields":"","values":False},
                      "orientation":"auto","textMode":"value","colorMode":"value",
                      "graphMode":"none" if field=="state_code" else "area",
                      "justifyMode":"auto"})
    return p


def series(i, title, field, unit, pos, description):
    p = base(i,title,"timeseries",pos)
    p.update(datasource=DS, description=description, targets=target(field,"series"),
             fieldConfig={"defaults":{"unit":unit,"color":fixed(COLORS[field]),
                 "custom":{"drawStyle":"line","lineInterpolation":"linear","lineWidth":2,
                           "fillOpacity":14,"gradientMode":"opacity","showPoints":"never",
                           "pointSize":4,"spanNulls":False,"axisPlacement":"auto",
                           "scaleDistribution":{"type":"linear"}}},"overrides":[]},
             options={"legend":{"showLegend":False},
                      "tooltip":{"mode":"single","sort":"none"}})
    return p


def row(i,title,y):
    p=base(i,title,"row",(0,y,24,1))
    p.update(collapsed=False,panels=[])
    return p


def main():
    if PATH.exists() and not BACKUP.exists():
        BACKUP.write_bytes(PATH.read_bytes())
    header=base  (100,"","text",(0,0,24,3))
    header.update(options={"mode":"markdown","content":
        "## Supervision du nœud\\nÉtat du modèle et mesures des capteurs · Actualisation automatique toutes les 5 s"})
    # Decode the markdown line break for Grafana.
    header["options"]["content"]=header["options"]["content"].replace("\\n","\n")
    panels=[header,
      stat(1,"Diagnostic Edge AI","state_code","short",(0,3,6,5),"Dernier diagnostic reçu."),
      stat(2,"Température","temperature_c","celsius",(6,3,6,5),"Température mesurée par le DHT22."),
      stat(3,"Humidité","humidity_pct","percent",(12,3,6,5),"Humidité relative."),
      stat(4,"Distance","distance_cm","suffix: cm",(18,3,6,5),"Dernière distance reçue."),
      row(101,"Vibrations et modèle",8),
      series(5,"Vibration RMS","rms_x","accG",(0,9,12,9),"Accélération RMS en g."),
      series(6,"Fréquence dominante","f_dom_x","hertz",(12,9,6,9),"Fréquence dominante en Hz."),
    ]
    gauge=base(10,"Confiance du modèle","gauge",(18,9,6,9))
    gauge.update(datasource=DS,targets=target("score","last"),
                 fieldConfig={"defaults":{"unit":"percent","min":0,"max":100,"decimals":1,
                                          "color":fixed(COLORS["score"])},"overrides":[]},
                 options={"reduceOptions":{"calcs":["lastNotNull"],"fields":"","values":False},
                          "orientation":"auto","showThresholdLabels":False,
                          "showThresholdMarkers":False})
    panels.extend([gauge,row(102,"Environnement",18),
      series(7,"Température dans le temps","temperature_c","celsius",(0,19,8,8),"Température en °C."),
      series(8,"Humidité dans le temps","humidity_pct","percent",(8,19,8,8),"Humidité relative en %."),
      series(9,"Distance dans le temps","distance_cm","suffix: cm",(16,19,8,8),"Distance en cm."),
      row(103,"Historique des diagnostics",27)])
    timeline=base(11,"État au fil du temps","state-timeline",(0,28,24,6))
    timeline.update(datasource=DS,targets=target("state_code","state"),
                    fieldConfig={"defaults":{"mappings":MAPPINGS,"color":{"mode":"thresholds"},
                      "thresholds":{"mode":"absolute","steps":[{"color":"green","value":None},
                          {"color":"orange","value":1},{"color":"purple","value":2},
                          {"color":"red","value":3}]}},"overrides":[]},
                    options={"mergeValues":True,"showValue":"auto","rowHeight":0.8,
                             "legend":{"showLegend":True,"displayMode":"list","placement":"bottom"},
                             "tooltip":{"mode":"single","sort":"none"}})
    panels.append(timeline)
    doc={"uid":"pm-node","title":"Maintenance prédictive – Nœud",
         "tags":["maintenance","multisensor"],"style":"dark","timezone":"browser",
         "refresh":"5s","schemaVersion":39,"version":3,
         "time":{"from":"now-15m","to":"now"},"panels":panels,
         "templating":{"list":[{"name":"source","label":"Source","type":"custom",
             "query":"Simulation : simulation,STM32 : stm32",
             "current":{"text":"Simulation","value":"simulation"},
             "options":[{"text":"Simulation","value":"simulation","selected":True},
                        {"text":"STM32","value":"stm32","selected":False}]}]}}
    text=json.dumps(doc,ensure_ascii=False,indent=2)+"\n"
    PATH.write_text(text.replace("__SOURCE__",chr(36)+"{source}"),encoding="utf-8")


if __name__=="__main__":
    main()
