
import React, { useState, useEffect } from 'react';

const UserForm = () => {
    const [userTicker, setUserTicker] = useState("");
    const [userTickerForm, setUserTickerForm] = useState("");
    const [tickers, setTickers] = useState([]);
    const [features, setFeatures] = useState({});

    useEffect(() => {
        fetch('/tickers.json')
            .then(response => response.json())
            .then(data => {
                const tickerList = Object.values(data).map(
                    company => company.ticker
                );

                setTickers(tickerList);
                console.log(tickerList);
            })
            .catch(error => {
                console.error('Error fetching data:', error);
            });
    }, []);

    const submitForm = () => {
    fetch(`http://127.0.0.1:5000/features/${userTicker}`)
      .then(response => response.json())
      .then(data => {
        console.log(data);
        setFeatures(data);
        console.log(features)
      })
      .catch(error => {
        console.error('Error fetching data:', error);
      });
    }


    return (
        <div>
            <input
                value={userTickerForm}
                onChange={(e) => setUserTickerForm(e.target.value)}
            />

            <select value={userTicker} onChange={(e) => setUserTicker(e.target.value)}>
                {tickers.map((ticker) => (
                    <>
                        <option key={ticker} value={ticker}>{ticker}</option>
                    </>
                ))}
            </select>

            <button onClick={submitForm}>Submit</button>
        </div>
    );
};

export default UserForm;
