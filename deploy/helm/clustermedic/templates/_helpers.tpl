{{- define "cm.image" -}}{{ .Values.image.repository }}:{{ .Values.image.tag | default .Chart.AppVersion }}{{- end }}
{{- define "cm.labels" -}}
app.kubernetes.io/name: clustermedic
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}
{{- define "cm.pod" -}}
automountServiceAccountToken: false
securityContext: {runAsNonRoot: true, runAsUser: 10001, fsGroup: 10001, seccompProfile: {type: RuntimeDefault}}
{{- end }}
{{- define "cm.container" -}}
image: {{ include "cm.image" . }}
imagePullPolicy: {{ .Values.image.pullPolicy }}
securityContext: {allowPrivilegeEscalation: false, readOnlyRootFilesystem: true, capabilities: {drop: [ALL]}}
{{- end }}
{{/* Each component gets only the secrets it needs: (list $ "KEY" ...) */}}
{{- define "cm.secretEnv" -}}
{{- $root := index . 0 }}
{{- range rest . }}
- name: {{ . }}
  valueFrom: {secretKeyRef: {name: {{ $root.Values.existingSecret }}, key: {{ . }}}}
{{- end }}
{{- if $root.Values.otlpEndpoint }}
- {name: OTEL_EXPORTER_OTLP_ENDPOINT, value: {{ $root.Values.otlpEndpoint | quote }}}
{{- end }}
- {name: CLUSTERMEDIC_CONFIG, value: /etc/clustermedic/app.yaml}
{{- end }}
