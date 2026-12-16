import { useEndDemoOnArrival } from "../hooks/useDemo";
import AuthCard from "../components/auth/AuthCard";
import DemoCallout from "../components/auth/DemoCallout";
import LoginForm from "../components/auth/LoginForm";

export default function LoginPage() {
  useEndDemoOnArrival();
  return (
    <AuthCard
      eyebrow="Welcome back"
      title="Log in to Youto"
      subtitle="Pick up your courses where you left off."
      after={<DemoCallout />}
    >
      <LoginForm />
    </AuthCard>
  );
}
