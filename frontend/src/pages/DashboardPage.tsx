import { useEffect } from "react";
import Navbar from "../components/common/Navbar";
import CourseGrid from "../components/dashboard/CourseGrid";
import Loading from "../components/common/Loading";
import { useCourseStore } from "../store/courseStore";
import { Link } from "react-router-dom";

export default function DashboardPage() {
  const { courses, isLoading, error, fetchCourses } = useCourseStore();

  useEffect(() => {
    fetchCourses();
  }, [fetchCourses]);

  return (
    <div className="page">
      <Navbar />
      <main className="container dashboard-main">
        <header className="dashboard-header">
          <h1 className="page-title">My Courses</h1>
          <Link to="/upload" id="new-course-btn" className="btn btn-primary btn-sm">
            + New Course
          </Link>
        </header>

        {isLoading ? (
          <Loading text="Loading your courses…" />
        ) : error ? (
          // Don't show "No courses yet." when the list simply failed to load (FE-6).
          <div
            className="error-banner flex flex-wrap items-center justify-between gap-3"
            role="alert"
          >
            <span>Couldn't load your courses: {error}</span>
            <button type="button" className="btn btn-sm btn-outline" onClick={() => fetchCourses()}>
              Retry
            </button>
          </div>
        ) : (
          <>
            <CourseGrid courses={courses} />
          </>
        )}
      </main>
    </div>
  );
}
