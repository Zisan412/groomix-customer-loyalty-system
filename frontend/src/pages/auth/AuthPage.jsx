import { useEffect, useState } from 'react';
import { ArrowLeft, ArrowRight, Leaf, LockKeyhole, Mail } from 'lucide-react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { Button } from '../../components/UI.jsx';

const registrationSecurityQuestions = [
  'What was the name of your first school?',
  'What is the name of your childhood best friend?',
  "What was your first pet's name?",
  'What is your favourite childhood place?',
];

export default function AuthPage({
  mode,
  onSignIn,
  onRegister,
  onStartPasswordReset,
  onVerifyPasswordReset,
  onCompletePasswordReset,
  notice,
  onRetrySession,
}) {
  const location = useLocation();
  const navigate = useNavigate();
  const [message, setMessage] = useState('');
  const [messageType, setMessageType] = useState('success');
  const [submitting, setSubmitting] = useState(false);
  const [remember, setRemember] = useState(false);
  const [forgotStep, setForgotStep] = useState('email');
  const [securityQuestion, setSecurityQuestion] = useState('');
  const [challengeId, setChallengeId] = useState('');
  const [resetToken, setResetToken] = useState('');
  const [form, setForm] = useState({
    name: '',
    email: '',
    password: '',
    passwordConfirmation: '',
    answer: '',
    securityQuestion: '',
    business: '',
  });
  const isRegister = mode === 'register';
  const isForgot = mode === 'forgot';
  const isForgotEmailStep = isForgot && forgotStep === 'email';
  const isForgotAnswerStep = isForgot && forgotStep === 'answer';
  const isForgotPasswordStep = isForgot && forgotStep === 'password';

  useEffect(() => {
    if (location.state?.registrationSuccess) {
      setMessage('Your account was created. Sign in with your credentials to continue.');
      setMessageType('success');
      navigate(location.pathname, { replace: true, state: null });
    } else if (location.state?.passwordResetSuccess) {
      setMessage('Your password has been changed. Sign in with your new password.');
      setMessageType('success');
      navigate(location.pathname, { replace: true, state: null });
    }
  }, [location.pathname, location.state, navigate]);

  const submit = async (event) => {
    event.preventDefault();
    setMessage('');
    setSubmitting(true);
    try {
      if (isForgotEmailStep) {
        const result = await onStartPasswordReset(form.email.trim());
        if (result.question && result.challenge_id) {
          setSecurityQuestion(result.question);
          setChallengeId(result.challenge_id);
          setForgotStep('answer');
        } else {
          setMessage(result.detail);
          setMessageType('success');
        }
      } else if (isForgotAnswerStep) {
        const result = await onVerifyPasswordReset(challengeId, form.answer);
        setResetToken(result.reset_token);
        setForm((current) => ({ ...current, answer: '' }));
        setForgotStep('password');
        setMessage('Answer verified. Choose a new password.');
        setMessageType('success');
      } else if (isForgotPasswordStep) {
        if (form.password !== form.passwordConfirmation) {
          throw new Error('The passwords do not match.');
        }
        await onCompletePasswordReset(resetToken, form.password);
        navigate('/login', { replace: true, state: { passwordResetSuccess: true } });
      } else if (isRegister) {
        const [firstName = '', ...lastName] = form.name.trim().split(/\s+/);
        await onRegister({
          email: form.email.trim(),
          password: form.password,
          first_name: firstName,
          last_name: lastName.join(' '),
          business_name: form.business.trim(),
          security_question: form.securityQuestion,
          security_answer: form.answer,
        });
        navigate('/login', { replace: true, state: { registrationSuccess: true } });
        return;
      } else {
        await onSignIn({ email: form.email.trim(), password: form.password }, remember);
        setForm((current) => ({ ...current, password: '' }));
      }
    } catch (error) {
      setMessage(error.message);
      setMessageType('error');
    } finally {
      setSubmitting(false);
    }
  };
  return <main className="auth-page">
    <section className="auth-visual"><Link to="/login" className="brand brand-light"><span className="brand-mark"><Leaf size={18} /></span>groomix</Link>
      <div className="auth-visual-copy"><span className="auth-kicker">Wholesale partner workspace</span><h1>Orders, credit, and rewards in one place.</h1><p>Run products, partner orders, payments, and loyalty without jumping between screens.</p>
        <div className="visual-stat"><div className="avatar-stack"><span>AW</span><span>DE</span><span>UG</span></div><span>Made for growing businesses</span></div>
      </div><span className="visual-caption">Sample workspace. Payments are not processed.</span>
    </section>
    <section className="auth-form-side"><div className="auth-mobile-brand"><Link to="/login" className="brand"><span className="brand-mark"><Leaf size={18} /></span>groomix</Link></div>
      <div className="auth-form-wrap">
        <p className="eyebrow">{isRegister ? 'JOIN OUR PARTNER NETWORK' : isForgot ? 'ACCOUNT SUPPORT' : 'WELCOME BACK'}</p>
        <h2>{isRegister ? 'Create your account' : isForgot ? 'Reset your password' : 'Sign in to Groomix'}</h2>
        <p className="auth-lead">{isRegister ? 'Create a wholesaler account with a few business details.' : isForgot ? 'Verify your security answer to choose a new password.' : 'Use your Groomix account credentials to continue.'}</p>
        {notice && <p className="inline-message inline-message-error" role="alert">{notice}</p>}
        {onRetrySession && <Button type="button" variant="secondary" className="full-button auth-retry" onClick={onRetrySession}>Retry session check</Button>}
        <form className="form-stack" onSubmit={submit}>
          {isRegister && <><label>Contact name<input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Your full name" /></label><label>Business name<input required value={form.business} onChange={(e) => setForm({ ...form, business: e.target.value })} placeholder="Your store or business" /></label></>}
          {isRegister && <>
            <label>Security question<select required value={form.securityQuestion} onChange={(e) => setForm({ ...form, securityQuestion: e.target.value })}>
              <option value="" disabled>Select a security question</option>
              {registrationSecurityQuestions.map((question) => <option key={question} value={question}>{question}</option>)}
            </select></label>
            <label>Security answer<input type="password" autoComplete="off" required minLength={3} maxLength={128} value={form.answer} onChange={(e) => setForm({ ...form, answer: e.target.value })} placeholder="Your answer" /></label>
          </>}
          {(!isForgot || isForgotEmailStep) && <label>Email address<span className="input-icon"><Mail size={16} /><input type="email" autoComplete="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} placeholder="you@business.com" /></span></label>}
          {isForgotAnswerStep && <><p className="inline-message" role="status">{securityQuestion}</p><label>Security answer<input type="password" autoComplete="off" required minLength={1} maxLength={128} value={form.answer} onChange={(e) => setForm({ ...form, answer: e.target.value })} /></label></>}
          {(!isForgot && !isRegister || isForgotPasswordStep) && <label>{isForgotPasswordStep ? 'New password' : 'Password'}<span className="input-icon"><LockKeyhole size={16} /><input type="password" autoComplete={isForgotPasswordStep ? 'new-password' : 'current-password'} minLength={isRegister || isForgotPasswordStep ? 8 : undefined} required value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} placeholder={isRegister || isForgotPasswordStep ? 'At least 8 characters' : 'Your password'} /></span></label>}
          {isForgotPasswordStep && <label>Confirm new password<input type="password" autoComplete="new-password" minLength={8} required value={form.passwordConfirmation} onChange={(e) => setForm({ ...form, passwordConfirmation: e.target.value })} /></label>}
          {isRegister && <label>Password<span className="input-icon"><LockKeyhole size={16} /><input type="password" autoComplete="new-password" minLength={8} required value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} placeholder="At least 8 characters" /></span></label>}
          {!isRegister && !isForgot && <div className="form-inline"><label className="checkbox-line"><input type="checkbox" checked={remember} onChange={(e) => setRemember(e.target.checked)} /> Keep me signed in for this tab</label><Link to="/forgot-password">Forgot password?</Link></div>}
          <Button type="submit" className="full-button" disabled={submitting}>{submitting ? 'Please wait…' : isRegister ? 'Create account' : isForgotEmailStep ? 'Find my question' : isForgotAnswerStep ? 'Verify answer' : isForgotPasswordStep ? 'Set new password' : 'Continue'} <ArrowRight size={16} /></Button>
          {message && <p className={`inline-message ${messageType === 'error' ? 'inline-message-error' : ''}`} role={messageType === 'error' ? 'alert' : 'status'}>{message}</p>}
        </form>
        {!isForgot && <p className="auth-switch">{isRegister ? 'Already a partner?' : 'New to Groomix?'} <Link to={isRegister ? '/login' : '/register'}>{isRegister ? 'Sign in' : 'Create an account'}</Link></p>}
        <p className="demo-note">Sign in with your Groomix account · Payments are not processed here</p>
        {isForgot && <Link className="back-link" to="/login"><ArrowLeft size={15} /> Back to sign in</Link>}
      </div>
    </section>
  </main>;
}
