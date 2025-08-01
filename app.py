from flask import Flask, render_template, request, redirect, url_for, session
from flask_mysqldb import MySQL
from werkzeug.security import generate_password_hash, check_password_hash
import config  # Contains MYSQL_* settings

app = Flask(__name__)
app.secret_key = 'your_secret_key'

# ------------------ MySQL Config ------------------ #
app.config['MYSQL_HOST'] = config.MYSQL_HOST
app.config['MYSQL_USER'] = config.MYSQL_USER
app.config['MYSQL_PASSWORD'] = config.MYSQL_PASSWORD
app.config['MYSQL_DB'] = config.MYSQL_DB

mysql = MySQL(app)

# ------------------ Routes ------------------ #

@app.route('/')
def index():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM addresses WHERE user_id = %s", (session['user_id'],))
    addresses = cur.fetchall()
    cur.close()

    return render_template('dashboard.html', username=session['user_name'], addresses=addresses)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        hashed_password = generate_password_hash(password)

        cur = mysql.connection.cursor()
        try:
            cur.execute("INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
                        (name, email, hashed_password))
            mysql.connection.commit()
            return redirect(url_for('login'))
        except Exception as e:
            mysql.connection.rollback()
            return f"❌ Registration Error: {e}"
        finally:
            cur.close()
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM users WHERE email = %s", (email,))
        user = cur.fetchone()
        cur.close()

        if user and check_password_hash(user[3], password):  # password_hash is at index 3
            session['user_id'] = user[0]
            session['user_name'] = user[1]
            return redirect(url_for('index'))
        else:
            return render_template('login.html', error="Invalid email or password.")
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/add_address', methods=['GET', 'POST'])
def add_address():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        name = request.form['name']
        address_line1 = request.form['address_line1']
        address_line2 = request.form['address_line2']
        city = request.form['city']
        state = request.form['state']
        postal_code = request.form['postal_code']
        country = request.form['country']

        cur = mysql.connection.cursor()
        try:
            cur.execute("""
                INSERT INTO addresses (user_id, name, address_line1, address_line2, city, state, postal_code, country)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (session['user_id'], name, address_line1, address_line2, city, state, postal_code, country))
            mysql.connection.commit()
            return redirect(url_for('index'))
        except Exception as e:
            mysql.connection.rollback()
            return f"❌ Address Insertion Error: {e}"
        finally:
            cur.close()

    return render_template('add_address.html')

@app.route('/edit_address/<int:id>', methods=['GET', 'POST'])
def edit_address(id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    cur = mysql.connection.cursor()
    if request.method == 'POST':
        name = request.form['name']
        address_line1 = request.form['address_line1']
        address_line2 = request.form['address_line2']
        city = request.form['city']
        state = request.form['state']
        postal_code = request.form['postal_code']
        country = request.form['country']

        cur.execute("""
            UPDATE addresses
            SET name = %s, address_line1 = %s, address_line2 = %s, city = %s, state = %s, postal_code = %s, country = %s
            WHERE id = %s AND user_id = %s
        """, (name, address_line1, address_line2, city, state, postal_code, country, id, session['user_id']))
        mysql.connection.commit()
        cur.close()
        return redirect(url_for('index'))
    else:
        cur.execute("SELECT * FROM addresses WHERE id = %s AND user_id = %s", (id, session['user_id']))
        address = cur.fetchone()
        cur.close()
        if not address:
            return "Unauthorized or address not found", 403
        return render_template('edit_address.html', address=address)

@app.route('/delete_address/<int:id>')
def delete_address(id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM addresses WHERE id = %s AND user_id = %s", (id, session['user_id']))
    mysql.connection.commit()
    cur.close()
    return redirect(url_for('index'))

# ------------------ Run ------------------ #
if __name__ == '__main__':
    app.run(debug=True)
