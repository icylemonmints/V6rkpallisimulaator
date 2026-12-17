"""
Töö nimi: Võrkpallirotatsioonide simulaator
Töö autorid: Maria Alas, Ellen H. Möls

Programmis kasutatakse PySide6 moodulit, mis baseerub Qt-l.
Koodi kirjutamisel on kasutatud ChatGPT ja Claude'i abi.
"""

import sys
from PySide6.QtWidgets import (
    QApplication, QFrame, QMainWindow,
    QGraphicsScene, QGraphicsView,
    QGraphicsRectItem,QGraphicsLineItem,QGraphicsEllipseItem,QGraphicsSimpleTextItem,QGraphicsTextItem,
    QHBoxLayout, QVBoxLayout,
    QWidget, QPushButton, QMessageBox
)
from PySide6.QtGui import QBrush, QPen, QColor, QFont, QPalette
from PySide6.QtCore import (
    QParallelAnimationGroup, QPointF, QVariantAnimation, Qt, Signal
)

# koordinaadid mängijate väljakule asetamiseks
asetused = {
    4: (1.5, 2), 3: (4.5, 2), 2: (7.5, 2),
    5: (1.5, 6), 6: (4.5, 6), 1: (7.5, 6)
}
eesliin = (4, 3, 2)
tagaliin = (5, 6, 1)

# vastuvõtu asendid sõltuvalt süsteemi nihkest
vastuvotu_asendid = [[(8.2, 5.5), (7, 5), (4.5, 2), (1, 3), (2, 5.8), (4.5, 6.2)], 
                     [(4.8, 2), (7.5, 6), (7, 3), (6, 1), (1.5, 5), (4.2, 7.5)],
                     [(1, 2.8), (4.5, 6.5), (7.2, 6.2), (8, 3.5), (1.8, 5.5), (0.8, 1)],
                     [(0.8, 1), (4.2, 6.2), (6.8, 6), (8.2, 4), (1.8, 5), (1.2, 2.5)],
                     [(6, 1.5), (1.5, 5), (4, 6.2), (6, 7.8), (7.5, 6), (8, 3)],
                     [(7, 2), (1.8, 5.5), (1, 2), (3, 8), (4.5, 6), (7.5, 6)]]

rollid = ["S", "N", "T", "D", "N", "T"]
# S - sidemängija
# N - nurgaründaja
# T - temporündaja
# D - diagonaalründaja

class PlatsiTegevus(QWidget):
    """Loob akna, kust on näha väljakut ja mängijaid."""
    
    def __init__(self):
        """Loo plats, joonista mängijad ja kuva need aknas."""
        
        super().__init__()
        self.S = 50
        self.nihe = 0       # näitab, mitu korda on mängijad võrreldes algse asetusega edasi liikunud
        self.valmisRünnakuks = True       # näitab, kas animatsiooni nupp liigutab mängijad ründeasetusse või blokiasetusse
        
        self.scene = QGraphicsScene(0, 0, 10*self.S, 10*self.S)   # koht, kus asuvad objektid
        self.scene.setBackgroundBrush(QBrush(QColor("#2D2D2D")))
        self.view = QGraphicsView(self.scene)   # aken, mille kaudu kasutaja neid objekte näeb
        self.view.setFixedSize(10*self.S + 2*self.S, 10*self.S + 2*self.S)
        self.view.setFrameShape(QFrame.Shape.NoFrame)
        
        # väljaku loomine
        self.plats = QGraphicsRectItem(0.5*self.S, 0.5*self.S, 9*self.S, 9*self.S)
        self.plats.setBrush(QBrush(QColor("#cb784f")))
        self.plats.setPen(QPen(Qt.NoPen))
        self.scene.addItem(self.plats)

        # kolmemeetrijoon
        kolm_meetrit = QGraphicsLineItem(0.5*self.S, 0.5*self.S + 3*self.S, 9.5*self.S, 0.5*self.S + 3*self.S)
        joone_stiil = QPen(QColor("white"), 3)
        joone_stiil.setCapStyle(Qt.FlatCap)
        kolm_meetrit.setPen(joone_stiil)
        self.scene.addItem(kolm_meetrit)

        # mängijad kogutakse järjendisse, et oleks hiljem hea neid liigutada
        self.mangijad = []
        for n in range(1, 7):
            roll = rollid[n-1]
            mangija = self.joonista_mangija(roll, n)
            self.mangijad.append(mangija)        

        layout = QHBoxLayout(self)
        layout.addWidget(self.view)
        
    def joonista_mangija(self, roll, positsioon):
        """Lisa stseeni ring, mis tähistab mängijat."""
        
        r = 0.6 * self.S  # ringi raadius
        x, y = asetused[positsioon]

        ring = QGraphicsEllipseItem(-r, -r, 2*r, 2*r)
        ring.setBrush(QBrush(QColor("#FFFFFF")))
        ring.setPen(QPen(Qt.PenStyle.NoPen))
        ring.setPos((0.5 + x)*self.S, (0.5 + y)*self.S)   # paneb paika mängija (ehk ringi keskpaiga) koordinaadid

        tekst = QGraphicsSimpleTextItem(roll, ring)     # tekst on ringi alamobjekt, seega käib ringiga kaasas
        tekst.setFont(QFont("Calibri", 20))
        kast = tekst.boundingRect()     # teksti ümber tekib mõtteline ristkülik, muutuja "kast" kirjeldab selle mõõtmeid ja koordinaate ringi suhtes
        tekst.setPos(-kast.width() / 2, -kast.height() / 2)     # seab mõttelise kasti ülemise vasaku nurga koordinaadid nii, et tekst ise jääks ringi keskele

        ring.silt = tekst   # silt on see tekst, mis ringi sees kuvatakse
        self.scene.addItem(ring)
        return ring

    def roteeru(self, suund):
        """Liiguta kõik mängijad platsil ühe koha võrra edasi või tagasi."""
       
        self.nihe = (self.nihe + suund) % 6       # nihe jääb alati vahemikku 0...5
        for i in range(6):
            koht = (i + 6 - self.nihe) % 6 + 1
            x, y = asetused[koht]        # mängija uuteks koordinaatideks saavad talle eelneva või järgneva tsooni koordinaadid
            self.mangijad[i].setPos((0.5 + x)*self.S, (0.5 + y)*self.S)
            self.kontrolli_libero(i, koht, (5,6))

        self.selgitused.setPlainText("Ametlikult asetsevad mängijad väljakul nii, selle põhjal korraldatakse ka nende korraline edasi liikumine platsil.")

    def kontrolli_libero(self, i, koht, tsoonid):
        """Kui tempomängija on vahetunud tagaliinis libero vastu, muuda vastava ringi värv ja tekst vastavaks."""
        
        roll = rollid[i]
        if roll == "T" and (koht in tsoonid):
            roll = "L"
            varv = "#A1EBFF"
        else:
            varv = "#FFFFFF"
        self.mangijad[i].silt.setText(roll)
        self.mangijad[i].setBrush(QBrush(QColor(varv)))

    def vastuvotu_asendisse(self):
        """Liiguta mängijad servi vastu võtmiseks strateegiliselt õigete kohtade peale, samal ajal lähtudes võrkpalli reeglitest."""
        
        koordinaadid = vastuvotu_asendid[self.nihe]
        for i in range(6):
            x, y = koordinaadid[i]
            self.mangijad[i].setPos(self.S*(0.5 + x), self.S*(0.5 + y))
            
            koht = (i + 6 - self.nihe) % 6 + 1
            self.kontrolli_libero(i, koht, (1, 5, 6))

        self.selgitused.setPlainText("Mängijad on sellises asendis, kus neil on hea servi vastu võtta.\n" \
                                    "Iga mängija peab olema õigesti nende mängijate suhtes, kes on selles asetuses temaga külgnevates tsoonides.")
       
    def ründeasetus(self, mangija):
        """Liiguta mängijad rünnaku asukohtadesse."""

        indeks = self.mangijad.index(mangija)
        tsoon = (indeks + 6 - self.nihe) % 6 + 1
        match indeks:
            
            case 0:  # sidemängija
                lõppasukoht = (self.S*(0.5 + 6.5), self.S*(0.5 + 1))
            
            case 1:  # esimene nurgaründaja
                if tsoon in eesliin:
                    if tsoon == 2:
                        lõppasukoht = (self.S*(0.5 + 8.4), self.S*(0.5 + 3))
                    else:    
                        lõppasukoht = (self.S*(0.5 + 1), self.S*(0.5 + 3))
                else:
                    lõppasukoht = (self.S*(0.5 + 4.5), self.S*(0.5 + 7))

            case 2:  # esimene temporündaja
                if tsoon in eesliin:
                    lõppasukoht = (self.S*(0.5 + 4.5), self.S*(0.5 + 3))
                else:
                    lõppasukoht = (self.S*(0.5 + 2), self.S*(0.5 + 6))
        
            case 3:  # diagoonalründaja
                if tsoon in eesliin:
                    if tsoon == 4:
                        lõppasukoht = (self.S*(0.5 + 1), self.S*(0.5 + 3))
                    else:
                        lõppasukoht = (self.S*(0.5 + 8.4), self.S*(0.5 + 3))
                else:
                    lõppasukoht = (self.S*(0.5 + 8.4), self.S*(0.5 + 4.5))
        
            case 4: # teine nurgaründaja
                if tsoon in eesliin:
                    if tsoon == 2:
                        lõppasukoht = (self.S*(0.5 + 8.4), self.S*(0.5 + 3))
                    else:
                        lõppasukoht = (self.S*(0.5 + 1), self.S*(0.5 + 3))
                else:
                    lõppasukoht = (self.S*(0.5 + 4.5), self.S*(0.5 + 8))
        
            case 5: # teine temporündaja
                if tsoon in eesliin:
                    lõppasukoht = (self.S*(0.5 + 4.5), self.S*(0.5 + 3))
                else:
                    lõppasukoht = (self.S*(0.5 + 2), self.S*(0.5 + 5))
        
        self.selgitused.setPlainText("Mängijad on valmis ründama.") 
        return lõppasukoht

    def blokiasetus(self, mangija):
        """Liiguta mängijad kaitse asukohtadesse."""

        indeks = self.mangijad.index(mangija)
        tsoon = (indeks + 6 - self.nihe) % 6 + 1
        match indeks:           

            case 0: # sidemängija
                if tsoon in eesliin:
                    lõppasukoht = (self.S*(0.5 + 7), self.S*(0.5 + 1))
                else:
                    lõppasukoht = (self.S*(0.5 + 8), self.S*(0.5 + 5.5))
            
            case 1: # esimene nurgaründaja
                if tsoon in eesliin:
                    lõppasukoht = (self.S*(0.5 + 2.5), self.S*(0.5 + 1))
                else:
                    lõppasukoht = (self.S*(0.5 + 4.5), self.S*(0.5 + 7))
           
            case 2: # esimene temporündaja
                if tsoon in eesliin:
                    lõppasukoht = (self.S*(0.5 + 4.5), self.S*(0.5 + 1))
                else:
                    lõppasukoht = (self.S*(0.5 + 1), self.S*(0.5 + 5.5))
            
            case 3: # diagonaalründaja
                if tsoon in eesliin:
                    lõppasukoht = (self.S*(0.5 + 7), self.S*(0.5 + 1))
                else:
                    lõppasukoht = (self.S*(0.5 + 8), self.S*(0.5 + 5.5))
            
            case 4: # teine nurgaründaja
                if tsoon in eesliin:
                    lõppasukoht = (self.S*(0.5 + 2.5), self.S*(0.5 + 1))
                else:
                    lõppasukoht = (self.S*(0.5 + 4.5), self.S*(0.5 + 7))
            
            case 5: # teine temporündaja
                if tsoon in eesliin:
                    lõppasukoht = (self.S*(0.5 + 4.5), self.S*(0.5 + 1))
                else:
                    lõppasukoht = (self.S*(0.5 + 1), self.S*(0.5 + 5.5))
        
        self.selgitused.setPlainText("Esiliin on blokis, tagaliin läheb kaitseasendisse.")
        return lõppasukoht
    
    def animatsiooni_näitamine(self):
        """Tee mängijate liikumised rünnakusse ja blokki sujuvaks."""

        self.animatsioonid = QParallelAnimationGroup(self)
        
        for mangija in self.mangijad:
            self.animatsioon = QVariantAnimation(self)
            if self.valmisRünnakuks:
                x, y = self.ründeasetus(mangija)
            else:
                x, y = self.blokiasetus(mangija)
            self.animatsioon.setStartValue(mangija.pos())
            self.animatsioon.setEndValue(QPointF(x, y))
            self.animatsioon.setDuration(2000)
            self.animatsioonid.addAnimation(self.animatsioon)
            self.animatsioon.valueChanged.connect(lambda pos, m=mangija: m.setPos(pos))
        
        self.animatsioonid.start()
        self.valmisRünnakuks = not self.valmisRünnakuks
        
class Nupud(QWidget):
    """
    Loob akna juhtnuppude näitamiseks.
    Juhtnupud on signaalidega ühendatud PlatsiTegevus klassis asuvate meetoditega.
    """
    
    edasi = Signal()
    tagasi = Signal()
    vastuvõttu = Signal()
    animeerimine = Signal()
    
    def __init__(self):
        super().__init__()

        self.roteeru_edasi = QPushButton("Rotatsioon edasi")
        self.roteeru_edasi.clicked.connect(self.edasi)
        self.roteeru_edasi.setStyleSheet("background-color: #5BA9B3; color: black;")

        self.roteeru_tagasi = QPushButton("Rotatsioon tagasi")
        self.roteeru_tagasi.clicked.connect(self.tagasi)
        self.roteeru_tagasi.setStyleSheet("background-color: #5BA9B3; color: black;") #6081D1

        self.vastuvõtunupp = QPushButton("Vastuvõtu asendisse")
        self.vastuvõtunupp.clicked.connect(self.vastuvõttu)
        self.vastuvõtunupp.setStyleSheet("background-color: #5B7DB3; color: black;")

        self.animeerimisnupp = QPushButton("Liigu edasi")
        self.animeerimisnupp.clicked.connect(self.animeerimine)
        self.animeerimisnupp.setStyleSheet("background-color: #655BB3; color: black;")

        roteerumised = QHBoxLayout()
        roteerumised.addWidget(self.roteeru_tagasi)
        roteerumised.addWidget(self.roteeru_edasi)
        layout = QVBoxLayout(self)
        layout.addLayout(roteerumised)
        layout.addWidget(self.vastuvõtunupp)
        layout.addWidget(self.animeerimisnupp)

class Tekstikast(QWidget):
    """Loob tekstikasti, kus on selgitused, mis kirjeldavad sel hetkel platsil toimuvat."""
    
    def __init__(self):
        super().__init__()
        self.stseen = QGraphicsScene()
        self.vaade = QGraphicsView()
        self.vaade.setScene(self.stseen)
        self.vaade.setFixedSize(250, 250)
        self.vaade.setFrameShape(QFrame.Shape.NoFrame)

        kast = QGraphicsRectItem(0, 0, 250, 250)
        kast.setBrush(QBrush(QColor("#B0CAD6")))
        kast.setPen(QPen(Qt.PenStyle.NoPen))
                            
        self.selgitus = QGraphicsTextItem()
        self.selgitus.setPlainText("Ametlikult asetsevad mängijad väljakul nii, selle põhjal korraldatakse ka nende korraline edasi liikumine platsil.")       
        self.selgitus.setTextWidth(200)
        self.selgitus.setPos(13,11)     

        self.stseen.addItem(kast)
        self.stseen.addItem(self.selgitus)
        layout = QHBoxLayout(self)
        layout.addWidget(self.vaade)

class MainWindow(QMainWindow):
    """Loob akna, et näha väljakut, mängijaid ja nuppe, mis on eelnevalt defineeritud."""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Võrkpallirotatsioonide simulaator")
        self.setPalette(QPalette(QColor("#2D2D2D")))#2D2D2D #484848

        self.valjak = PlatsiTegevus()  
        self.juhtimine = Nupud()
        self.juhtimine.setFixedWidth(275)
        self.selgitused = Tekstikast()
        self.selgitused.setFixedWidth(275)

        # tekstikasti ja väljakuklassi ühendamine, et saaksime väljakul toimuvat kirjeldada
        self.valjak.selgitused = self.selgitused.selgitus

        # signaalide ühendamine meetoditega
        self.juhtimine.edasi.connect(lambda: self.valjak.roteeru(1))
        self.juhtimine.tagasi.connect(lambda: self.valjak.roteeru(-1))
        self.juhtimine.vastuvõttu.connect(self.valjak.vastuvotu_asendisse)
        self.juhtimine.animeerimine.connect(self.valjak.animatsiooni_näitamine)

        parem_tulp = QVBoxLayout()
        parem_tulp.addStretch(1)
        parem_tulp.addWidget(self.juhtimine, 1)
        parem_tulp.addWidget(self.selgitused, 2)
        parem_tulp.addStretch(1)

        näidatav_widget = QWidget()
        layout = QHBoxLayout(näidatav_widget)
        layout.addStretch(1)
        layout.addWidget(self.valjak)
        layout.addLayout(parem_tulp)
        layout.addStretch(1)
        self.setCentralWidget(näidatav_widget)

    def sissejuhatus(self):
        """Kuvab programmi kasutamise juhised, kui rakendus käivitatakse."""
        
        tekstikast = QMessageBox(self)
        tekstikast.setWindowTitle("Tervitus")
        tekstikast.setText("Heii!!\n\n" \
                            "Siin on võrkpallimängu mudel, mida saad õpieesmärkidel kasutada.\n\n" \
                            "'Rotatsiooni' nuppudega saad asetust liigutada.\n" \
                            "'Vastuvõtu asendisse' nupp paigutab mängijad servi vastuvõtu jaoks sobivasse kohta.\n" \
                            "'Liigu edasi' nupp näitab liikumist rünnakusse ja sealt edasi blokki.")
        varvid = QPalette()
        varvid.setColor(QPalette.Window, QColor("#302017"))
        varvid.setColor(QPalette.WindowText, QColor("#FFFFFF"))
        tekstikast.setPalette(varvid)
        tekstikast.exec()

def main():
    """Põhiprogramm, mis käivitab rakenduse."""
    
    app = QApplication(sys.argv)
    app.setFont(QFont("Calibri"))
    window = MainWindow()
    window.show()
    window.sissejuhatus()
    sys.exit(app.exec())

if __name__ == "__main__": 
    main()