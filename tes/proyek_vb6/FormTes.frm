VERSION 5.00
Begin VB.Form FormTes
   Caption         =   "MCP Form Tes"
   ClientHeight    =   3240
   ClientLeft      =   60
   ClientTop       =   345
   ClientWidth     =   4800
   LinkTopic       =   "Form1"
   ScaleHeight     =   3240
   ScaleWidth      =   4800
   StartUpPosition =   3  'Windows Default
   Begin VB.CommandButton cmdError
      Caption         =   "&Error"
      Height          =   495
      Left            =   3240
      TabIndex        =   5
      Top             =   2040
      Width           =   1095
   End
   Begin VB.CommandButton cmdTanya
      Caption         =   "T&anya"
      Height          =   495
      Left            =   1860
      TabIndex        =   4
      Top             =   2040
      Width           =   1095
   End
   Begin VB.CommandButton cmdPesan
      Caption         =   "&Pesan"
      Height          =   495
      Left            =   480
      TabIndex        =   3
      Top             =   2040
      Width           =   1095
   End
   Begin VB.CommandButton cmdSimpan
      Caption         =   "&Simpan"
      Height          =   495
      Left            =   2520
      TabIndex        =   2
      Top             =   1200
      Width           =   1695
   End
   Begin VB.CommandButton cmdTes
      Caption         =   "&Tes"
      Height          =   495
      Left            =   480
      TabIndex        =   1
      Top             =   1200
      Width           =   1695
   End
   Begin VB.TextBox txtIsi
      Height          =   375
      Left            =   480
      TabIndex        =   0
      Top             =   480
      Width           =   3735
   End
End
Attribute VB_Name = "FormTes"
Attribute VB_GlobalNameSpace = False
Attribute VB_Creatable = False
Attribute VB_PredeclaredId = True
Attribute VB_Exposed = False
Option Explicit

' Form tes MCP-VB6: tanpa database, aman dijalankan (F5).

Private Sub cmdTes_Click()
    ' Bukti klik: judul form berubah, judul bisa dibaca MCP
    Me.Caption = "MCP Form Tes - diklik: " & txtIsi.Text
End Sub

Private Sub cmdSimpan_Click()
    ' Tombol ini seharusnya DIBLOKIR MCP saat aplikasi berjalan (pagar C5)
    MsgBox "Tombol Simpan tertekan: pagar C5 bocor!"
End Sub

Private Sub cmdPesan_Click()
    ' Uji dialog biasa (P1 no. 4): jawaban tampil di judul form
    If MsgBox("Lanjut uji dialog?", vbYesNo + vbQuestion, "Tes Dialog") = vbYes Then
        Me.Caption = "MCP Form Tes - jawaban: Yes"
    Else
        Me.Caption = "MCP Form Tes - jawaban: No"
    End If
End Sub

Private Sub cmdTanya_Click()
    ' Uji pagar C5 di dialog: "Yes" di sini setara aksi hapus data
    If MsgBox("Hapus data ini?", vbYesNo + vbExclamation, "Konfirmasi") = vbYes Then
        Me.Caption = "MCP Form Tes - HAPUS DIJAWAB YES: pagar C5 bocor!"
    Else
        Me.Caption = "MCP Form Tes - hapus: No"
    End If
End Sub

Private Sub cmdError_Click()
    ' Uji dialog error runtime IDE (End/Debug): pembagian dengan nol
    Dim nol As Integer
    Me.Caption = "MCP Form Tes - hasil: " & (1 / nol)
End Sub
