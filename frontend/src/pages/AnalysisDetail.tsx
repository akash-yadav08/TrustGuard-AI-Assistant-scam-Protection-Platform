import { Link, useParams } from "react-router-dom";
import AnalysisResult from "../components/AnalysisResult";
import { ErrorBanner, PageHeader, Spinner } from "../components/ui";
import { useFetch } from "../hooks/useFetch";
import { analyzeApi } from "../services/api";

export default function AnalysisDetail() {
  const id = Number(useParams().id);
  const { data, loading, error } = useFetch(() => analyzeApi.get(id), [id]);
  return (
    <>
      <PageHeader title="Analysis result" action={<Link to="/app/history" className="btn-secondary">Back to history</Link>} />
      {loading && <Spinner label="Loading result" />}
      <ErrorBanner message={error} />
      {data && <AnalysisResult a={data} />}
    </>
  );
}
