import logo from './logo.svg';
import './App.css';
import { useState } from 'react';
import UserForm from './components/UserForm';
function App() {
  const [ticker, setTicker] = useState("")
  const [features, setFeatures] = useState({})

  const submitTicker = () => {
    fetch(`http://127.0.0.1:5000/features/${ticker}`)
      .then(response => response.json())
      .then(data => {
        console.log(data);
        setFeatures(data);
      })
      .catch(error => {
        console.error('Error fetching data:', error);
      });
  }

  
  return (
  <div>
    <UserForm />
  </div>
  );
}

export default App;


// {
//     "ebitda_margin": 0.3761129660545353,
//     "eps_growth_qoq": 0.5405405405405406,
//     "eps_growth_yoy": 0.18257261410788383,
//     "fcf_margin": 0.23733660130718953,
//     "gross_margin": 0.48156649972175847,
//     "net_margin": 0.29284919309961044,
//     "ocf_growth": -0.0572515856236786,
//     "operating_margin": 0.35371452420701166,
//     "rd_ratio": 0.07575125208681135,
//     "revenue_growth_qoq": 0.40294720405972484,
//     "revenue_growth_yoy": 0.15655671761866463,
//     "sga_ratio": 0.052100723427935446,
//     "shareholder_yield_signal": null,
//     "trend_signal": true,
//     "volatility_30d": 0.014534026330119078,
//     "volatility_90d": 0.014912057151042388
// }