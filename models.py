from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime, timedelta

db = SQLAlchemy()

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(20), default='pengguna')
    status_anggota = db.Column(db.String(20), default='Pending')

class Buku(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    judul = db.Column(db.String(100), nullable=False)
    penulis = db.Column(db.String(100), nullable=False)
    kategori = db.Column(db.String(50), default='Umum') # Tambah kolom Kategori Buku
    stok = db.Column(db.Integer, default=1)

class Peminjaman(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.ForeignKey('user.id'), nullable=False)
    buku_id = db.Column(db.ForeignKey('buku.id'), nullable=False)
    status = db.Column(db.String(20), default='Dipinjam')
    tanggal_pinjam = db.Column(db.DateTime, default=datetime.now)
    tanggal_tenggat = db.Column(db.DateTime, default=lambda: datetime.now() + timedelta(days=7))
    tanggal_kembali = db.Column(db.DateTime, nullable=True)
    denda = db.Column(db.Integer, default=0)

    user = db.relationship('User', backref=db.backref('pinjaman', lazy=True))
    buku = db.relationship('Buku', backref=db.backref('dipinjam_oleh', lazy=True))