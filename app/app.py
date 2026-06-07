import time
import redis
import os
import pandas as pd
import matplotlib
matplotlib.use('Agg') # Prevents graphic errors inside Docker containers
import matplotlib.pyplot as plt
from flask import Flask, render_template
from dotenv import load_dotenv

load_dotenv() 
cache = redis.Redis(host=os.getenv('REDIS_HOST', 'redis'), port=6379, password=os.getenv('REDIS_PASSWORD'))
app = Flask(__name__)

# Ensure static folder exists for the chart image
os.makedirs('static', exist_ok=True)

def get_hit_count():
    retries = 5
    while True:
        try:
            return cache.incr('hits')
        except redis.exceptions.ConnectionError as exc:
            if retries == 0:
                raise exc
            retries -= 1
            time.sleep(0.5)

@app.route('/')
def hello():
    count = get_hit_count()
    return render_template('hello.html', count=count)

@app.route('/titanic')
def titanic():
    # Load Titanic dataset
    df = pd.read_csv('titanic.csv')
    
    # Take the top 5 rows and turn them into a visual HTML table
    table_html = df.head(5).to_html(classes='table table-striped')

    # Create a small chart breakdown of who survived
    survival_data = df.groupby(['Sex', 'Survived']).size().unstack()
    plt.figure(figsize=(6,4))
    survival_data.plot(kind='bar', stacked=True, color=['#e74c3c', '#2ecc71'])
    plt.title('Titanic Survival by Gender')
    plt.ylabel('Passenger Count')
    plt.xlabel('Gender')
    plt.legend(['Died', 'Survived'])
    plt.tight_layout()
    
    # Save the chart image directly into a static folder
    plt.savefig('static/titanic_chart.png')
    plt.close()

    return render_template('titanic.html', table_html=table_html)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=80, debug=True)