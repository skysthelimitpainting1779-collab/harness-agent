export default function handler(req: any, res: any) {
  res.status(200).json({
    root: {
      type: "Page",
      props: { title: "Telemetry Metrics" },
      children: [
        { type: "Metric", props: { label: "Global Pass Rate", value: "98.2%" } },
        { type: "LineChart", props: { data: [] } }
      ]
    }
  });
}
