from flask import Flask, render_template, redirect, url_for, request, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from models import db, User, Buku, Peminjaman

app = Flask(__name__)
app.config['SECRET_KEY'] = 'kunci_rahasia_perpustakaan_123'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///library.db'

db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

@login_manager.user_loader
@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))
    return User.query.get(int(user_id))

@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        role = request.form['role']
        
        user_terdaftar = User.query.filter_by(username=username).first()
        if user_terdaftar:
            flash('Username sudah digunakan! Silakan gunakan nama lain.', 'danger')
            return redirect(url_for('register'))
            
        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
        status_awal = 'Aktif' if role == 'admin' else 'Pending'
        
        new_user = User(username=username, password=hashed_password, role=role, status_anggota=status_awal)
        db.session.add(new_user)
        db.session.commit()
        
        flash('Registrasi Berhasil! Silakan login.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('dashboard_admin' if user.role == 'admin' else 'dashboard_user'))
        flash('Username atau password salah.', 'danger')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

# ==================== DASBOR ADMIN ====================
@app.route('/admin')
@login_required
def dashboard_admin():
    if current_user.role != 'admin':
        return "Akses Ditolak!", 403
    semua_buku = Buku.query.all()
    pinjaman_aktif = Peminjaman.query.filter_by(status='Dipinjam').all()
    riwayat_kembali = Peminjaman.query.filter_by(status='Dikembalikan').all()
    pendaftar_pending = User.query.filter_by(status_anggota='Pending').all()
    return render_template('dashboard_admin.html', buku=semua_buku, pinjaman_aktif=pinjaman_aktif, riwayat_kembali=riwayat_kembali, pendaftar_pending=pendaftar_pending)

@app.route('/admin/tambah', methods=['POST'])
@login_required
def tambah_buku():
    if current_user.role == 'admin':
        judul = request.form['judul']
        penulis = request.form['penulis']
        kategori = request.form['kategori']
        stok = request.form['stok']
        buku_baru = Buku(judul=judul, penulis=penulis, kategori=kategori, stok=stok)
        db.session.add(buku_baru)
        db.session.commit()
        flash('Buku berhasil ditambahkan!', 'success')
    return redirect(url_for('dashboard_admin'))

@app.route('/admin/edit/<int:id>', methods=['POST'])
@login_required
def edit_buku(id):
    if current_user.role == 'admin':
        buku = Buku.query.get_or_404(id)
        buku.judul = request.form['judul']
        buku.penulis = request.form['penulis']
        buku.kategori = request.form['kategori']
        buku.stok = request.form['stok']
        db.session.commit()
        flash('Buku berhasil diperbarui!', 'success')
    return redirect(url_for('dashboard_admin'))

@app.route('/admin/aktifkan-anggota/<int:user_id>')
@login_required
def aktifkan_anggota(user_id):
    if current_user.role == 'admin':
        user = User.query.get_or_404(user_id)
        user.status_anggota = 'Aktif'
        db.session.commit()
        flash(f'Akun {user.username} berhasil diaktifkan!', 'success')
    return redirect(url_for('dashboard_admin'))

@app.route('/admin/hapus/<int:id>')
@login_required
def hapus_buku(id):
    if current_user.role == 'admin':
        buku = Buku.query.get_or_404(id)
        db.session.delete(buku)
        db.session.commit()
        flash('Buku berhasil dihapus!', 'success')
    return redirect(url_for('dashboard_admin'))

# ==================== DASBOR PENGGUNA ====================
@app.route('/user')
@login_required
def dashboard_user():
    if current_user.role != 'pengguna':
        return redirect(url_for('dashboard_admin'))
        
    buku_fiksi = Buku.query.filter(Buku.stok > 0, Buku.kategori == 'Fiksi / Novel').all()
    buku_nonfiksi = Buku.query.filter(Buku.stok > 0, Buku.kategori != 'Fiksi / Novel').all()
    
    pinjaman_saya_aktif = Peminjaman.query.filter_by(user_id=current_user.id, status='Dipinjam').all()
    riwayat_saya_kembali = Peminjaman.query.filter_by(user_id=current_user.id, status='Dikembalikan').all()
    
    total_pinjam_aktif = len(pinjaman_saya_aktif)
    return render_template('dashboard_user.html', fiksi=buku_fiksi, nonfiksi=buku_nonfiksi, pinjaman_aktif=pinjaman_saya_aktif, riwayat_kembali=riwayat_saya_kembali, total_pinjam_aktif=total_pinjam_aktif)

@app.route('/user/pinjam/<int:id>')
@login_required
def pinjam_buku(id):
    if current_user.status_anggota != 'Aktif':
        flash('Akun Anda belum aktif! Silakan hubungi Admin.', 'danger')
        return redirect(url_for('dashboard_user'))
        
    jumlah_dipinjam = Peminjaman.query.filter_by(user_id=current_user.id, status='Dipinjam').count()
    if jumlah_dipinjam >= 3:
        flash('Batas maksimal peminjaman adalah 3 buku!', 'danger')
        return redirect(url_for('dashboard_user'))
        
    buku = Buku.query.get_or_404(id)
    if buku.stok > 0:
        buku.stok -= 1
        baru_pinjam = Peminjaman(user_id=current_user.id, buku_id=buku.id)
        db.session.add(baru_pinjam)
        db.session.commit()
        flash(f'Berhasil meminjam "{buku.judul}"', 'success')
    return redirect(url_for('dashboard_user'))

@app.route('/user/kembalikan/<int:id>')
@login_required
def kembalikan_buku(id):
    pinjaman = Peminjaman.query.get_or_404(id)
    if pinjaman.user_id == current_user.id and pinjaman.status == 'Dipinjam':
        buku = Buku.query.get(pinjaman.buku_id)
        buku.stok += 1
        
        pinjaman.status = 'Dikembalikan'
        pinjaman.tanggal_kembali = datetime.now()
        
        # Logika denda statis simulasi terlewat tanggal tenggat
        if pinjaman.tanggal_kembali > pinjaman.tanggal_tenggat:
            selisih_hari = (pinjaman.tanggal_kembali - pinjaman.tanggal_tenggat).days
            if selisih_hari > 0:
                pinjaman.denda = selisih_hari * 2000
                flash(f'Buku dikembalikan! Terlambat {selisih_hari} hari, denda Rp {pinjaman.denda:,}', 'warning')
            else:
                flash('Buku dikembalikan tepat waktu!', 'success')
        else:
            flash('Buku dikembalikan tepat waktu!', 'success')
            
        db.session.commit()
    return redirect(url_for('dashboard_user'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)