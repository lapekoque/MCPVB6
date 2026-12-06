VERSION 5.00
Begin VB.Form FormTes
   Caption         =   "MCP Form Tes"
   ClientHeight    =   2400
   ClientLeft      =   60
   ClientTop       =   345
   ClientWidth     =   4800
   LinkTopic       =   "Form1"
   ScaleHeight     =   2400
   ScaleWidth      =   4800
   StartUpPosition =   3  'Windows Default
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
