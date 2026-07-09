export default function handler(req: any, res: any) {
  res.status(200).json({
    root: {
      type: "Page",
      props: { title: "Personas" },
      children: [
        {
          type: "Table",
          props: { data: [] }
        }
      ]
    }
  });
}
