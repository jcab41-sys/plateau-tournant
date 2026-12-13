// ============================================================
//  PLATEAU TOURNANT photo / scan 3D  –  jcab41-sys/plateau-tournant
//  Imprimé sur Creality K2 (plateau 350 x 350)
//
//  Plateau Ø250 sur chemin de billes (20 billes Ø8, cage imprimée)
//  Axe central : roulement 608ZZ + vis M8 qui garde le plateau prisonnier
//  Entraînement : 28BYJ-48 -> pignon 20 dents -> couronne 80 dents (1:4)
//  Électronique : ESP32-C3 SuperMini, ULN2003, écran TFT 1,8", TTP223,
//                 potentiomètre B10K, 18650 + TP4056 + MT3608, interrupteur
//
//  Repère : Z = 0 sous le socle, Y négatif = face avant.
//  (*) = cote non mesurée, à vérifier au pied à coulisse avant d'imprimer
// ============================================================

piece = "assemblage"; // [assemblage, socle, plateau, cage, couronne, pignon, fond, trappe, cache, bouchon, bouton, coupe]

$fn = 96;

/* [Socle] */
R_socle   = 120;    // rayon extérieur du socle (Ø240)
ep        = 2.4;    // parois
H         = 52;     // dessus du pont (où roulent les billes)
pont_ep   = 5;      // épaisseur du pont
facade_l  = 160;    // largeur de la face avant plate
Yf        = sqrt(R_socle*R_socle - (facade_l/2)*(facade_l/2));  // distance centre -> face avant (89,4)

/* [Chemin de billes] */
bille     = 8;      // billes de 8 mm (20 dans ton coffret)
nb_billes = 20;
R_billes  = 80;     // rayon du cercle des billes
gorge_r   = 4.2;    // rayon de la gorge (bille + jeu)
z_bille   = H + 1.5;            // centre des billes (gorge de 2,5 dans le pont)
z_plateau = z_bille + 1.5;      // dessous du plateau (gorge de 2,5 dans le plateau)
cage_ep   = 2;
cage_larg = 12;

/* [Plateau] */
R_plateau = 125;    // Ø250
plateau_ep= 7;
jupe_r_int= R_socle + 1.2;
jupe_h    = 6;

/* [Axe central : 608ZZ + M8] */
rlt_d = 22; rlt_h = 7; rlt_bague_int = 11.5;  // 608ZZ ; appui seulement sur la bague intérieure
vis_d = 8.4;
tete_m8 = 13;  tete_m8_h = 5.5;   // tête hexagonale M8 (13 sur plats)
ecrou_m8 = 13; ecrou_m8_h = 8;    // écrou M8 Nylstop
bouchon_d = 24; bouchon_h = 1.5;

/* [Engrenages module 1] */
mod = 1;
z_couronne = 80;  z_pignon = 20;  // rapport 1:4
entraxe = mod*(z_couronne + z_pignon)/2;  // 50
cour_z0 = 34;  cour_h = 8;        // couronne de z = 34 à 42 (sous le roulement)
jeu_dents = 0.45;     // jeu entre les dents (impression FDM)
pointe_moins = 0.3;   // pointes des dents raccourcies (ne touchent pas le fond des creux)

/* [Moteur 28BYJ-48] */
mot_corps_d = 28;     //      corps
mot_corps_h = 19;     // (*)  hauteur du corps
mot_pattes  = 35;     //      entraxe des pattes (mesuré)
mot_decal   = 8;      // (*)  décalage axe / centre du corps
mot_rond_d  = 9;      //      rond autour de l'axe (mesuré)
mot_rond_h  = 2;      //      (mesuré)
axe_rond_h  = 2;      //      partie ronde de l'axe (mesuré)
axe_plats_h = 6;      //      partie à méplats : 8 mm en tout (mesuré depuis le dessus du rond)
axe_d = 5; axe_plats = 3;
pignon_jeu_bas = 0.5;
// le dessus du rond est à 0,5 sous le pignon, qui est à la hauteur de la couronne
mot_rond_haut = cour_z0 + pignon_jeu_bas;
mot_face  = mot_rond_haut - mot_rond_h;          // face du moteur (pattes) : z = 32.5
axe_xy    = [0, entraxe];
mot_xy    = [0, entraxe + mot_decal];

/* [Façade : positions (x, z) des commandes] */
z_cmd     = 28;           // hauteur de la ligne de commandes
// Écran TFT 1,8" – mesures du lecteur RFID (vu de face, nappe à gauche)
tft_pcb   = [56.2, 35.0];
tft_aa    = [35.04, 28.03];
tft_aa_c  = [32.8, 17.5]; // centre image depuis le bord GAUCHE et le bord du HAUT (±1)
tft_vitre = 2.8;          // (*) vitre + cadre au-dessus de la carte
tft_marge = 1.0;
tft_x     = 0;            // centre de l'image
inter_x   = -47;  inter = [12.7, 19.2];   // bascule du pad : 12,5 x 19 + 0,2
usb_x     = -66;  usb_fente = [12.5, 7];  // (*) prise USB-C du TP4056 (laisse entrer la fiche)
ttp_x     = 42;   ttp_pcb = [15.5, 11.5]; ttp_peau = 1.0;
pot_x     = 66;   pot_trou = 7.4;         // (*) filetage du potentiomètre (M7 ?)

/* [Fond] */
fond_ep  = 4;
vis_fond = [for (a = [60, 120, 200, 340]) [108*cos(a), 108*sin(a)]];
// Accu 18650 (glissé par la trappe du dessous)
accu_c   = [-15, -40];
accu_l   = 70.5;          // 65 mm + contacts à ressort (*)
accu_d   = 19.4;
// Cartes posées sur le fond : nom, centre, taille, hauteur (pour la vérification)
cartes = [
  ["TP4056",  [-66, -87 + 0.5 + 13], [17.5, 26], 7],    // prise USB-C vers l'avant
  ["MT3608",  [-81.5, 0],            [37, 17],   10],
  ["ESP32-C3",[0, 115.6 - 11.25],    [18, 22.5], 6],    // prise USB-C vers l'arrière
  ["ULN2003", [57, 56],              [35, 32],   14],
];
carte_cale = 1.5;   // les cartes reposent sur des cales de 1,5 mm

// ------------------------------------------------------------
//  OUTILS
// ------------------------------------------------------------
module contour_socle(r = R_socle, f = Yf) {
    intersection() { circle(r = r, $fn = 240); translate([-r, -f]) square([2*r, 2*r]); }
}
module tore(R, r, z) { translate([0, 0, z]) rotate_extrude($fn = 240) translate([R, 0]) circle(r = r, $fn = 48); }

function inv(a) = tan(a) - a*PI/180;   // involute (a en degrés)
module engrenage2d(m, z, jeu = 0) {
    pa = 20; rp = m*z/2; rb = rp*cos(pa); ra = rp + m - pointe_moins; rf = rp - 1.25*m;
    demi = 90/z + inv(pa)*180/PI - (jeu/2)/rp*180/PI;   // demi-épaisseur angulaire au cercle de base (deg)
    rs = [for (i = [0:10]) max(rb, rf) + (ra - max(rb, rf))*i/10];
    th = function(r) demi - inv(acos(rb/r))*180/PI;
    union() {
        circle(r = rf + 0.01, $fn = 4*z);
        for (k = [0:z-1]) rotate(k*360/z) polygon(concat(
            [[0, 0], [rf*cos(-th(rs[0])), rf*sin(-th(rs[0]))]],
            [for (r = rs) [r*cos(-th(r)), r*sin(-th(r))]],
            [for (i = [10:-1:0]) let(r = rs[i]) [r*cos(th(r)), r*sin(th(r))]],
            [[rf*cos(th(rs[0])), rf*sin(th(rs[0]))]]));
    }
}
module hexagone(sp, h) { cylinder(d = sp/cos(30), h = h, $fn = 6); }

// ------------------------------------------------------------
//  SOCLE (une pièce : paroi + pont + façade) – s'imprime À L'ENVERS
// ------------------------------------------------------------
module socle() {
    difference() {
        union() {
            // paroi
            linear_extrude(H) difference() { contour_socle(); offset(-ep) contour_socle(); }
            // pont
            translate([0, 0, H - pont_ep]) linear_extrude(pont_ep) contour_socle();
            // logement du 608
            translate([0, 0, cour_z0 + cour_h + 1]) cylinder(d = rlt_d + 10, h = H - (cour_z0 + cour_h + 1));
            // nervures sous le pont
            for (a = [0, 30, 150, 180, 210, 330])
                rotate(a) translate([46, -1.2, H - pont_ep - 6]) cube([R_socle - ep - 46, 2.4, 6.01]);
            // tubes des vis du fond
            for (p = vis_fond) translate([p[0], p[1], fond_ep]) cylinder(d = 8, h = H - fond_ep);
            // support du moteur (pattes vissées par-dessous)
            support_moteur();
            // cadre de l'écran
            translate([tft_x, -Yf + ep, z_cmd]) cadre_ecran();
        }
        // ------ creux ------
        // gorge du chemin de billes
        tore(R_billes, gorge_r, z_bille);
        // logement du 608 (par-dessous) + passage de la vis
        translate([0, 0, cour_z0 + cour_h + 1 - 0.01]) cylinder(d = rlt_d + 0.15, h = rlt_h + 0.01);
        translate([0, 0, 0]) cylinder(d = 14, h = H + 1);
        // fenêtre de l'écran
        translate([tft_x, -Yf - 1, z_cmd]) rotate([-90, 0, 0])
            linear_extrude(ep + 2) offset(r = 1) offset(delta = -1) square([tft_aa[0] + 2*tft_marge, tft_aa[1] + 2*tft_marge], center = true);
        translate([tft_x, -Yf - 0.01, z_cmd]) rotate([-90, 0, 0])   // petit chanfrein
            linear_extrude(0.8, scale = [(tft_aa[0] + 2*tft_marge)/(tft_aa[0] + 2*tft_marge + 1.6), (tft_aa[1] + 2*tft_marge)/(tft_aa[1] + 2*tft_marge + 1.6)])
                square([tft_aa[0] + 2*tft_marge + 1.6, tft_aa[1] + 2*tft_marge + 1.6], center = true);
        // interrupteur
        translate([inter_x - inter[0]/2, -Yf - 1, z_cmd - inter[1]/2]) cube([inter[0], ep + 2, inter[1]]);
        // prise de charge (USB-C du TP4056)
        z_usb = fond_ep + carte_cale + 1.6 + 1.6;
        translate([usb_x, -Yf - 1, z_usb]) rotate([-90, 0, 0]) linear_extrude(ep + 2)
            hull() for (dx = [-1, 1]) translate([dx*(usb_fente[0] - usb_fente[1])/2, 0]) circle(d = usb_fente[1], $fn = 32);
        // touche TTP223 : poche par l'intérieur, peau de 1 mm
        translate([ttp_x - ttp_pcb[0]/2 - 0.3, -Yf + ttp_peau, z_cmd - ttp_pcb[1]/2 - 0.3]) cube([ttp_pcb[0] + 0.6, ep, ttp_pcb[1] + 0.6]);
        translate([ttp_x, -Yf - 0.01, z_cmd]) rotate([-90, 0, 0]) difference() {   // anneau gravé
            cylinder(d = 20, h = 0.6); translate([0, 0, -1]) cylinder(d = 17.6, h = 3); }
        translate([ttp_x, -Yf - 0.01, z_cmd]) rotate([-90, 0, 0]) linear_extrude(0.6)   // triangle "lecture"
            polygon([[-2.5, -3.5], [-2.5, 3.5], [3.5, 0]]);
        // potentiomètre
        translate([pot_x, -Yf - 1, z_cmd]) rotate([-90, 0, 0]) cylinder(d = pot_trou, h = ep + 2, $fn = 48);
        // textes gravés
        for (t = [[usb_x, "CHARGE"], [inter_x, "MARCHE"], [ttp_x, "START"], [pot_x, "RÉGLAGE"]])
            translate([t[0], -Yf + 0.59, t[0] == usb_x ? 17 : 13]) rotate([90, 0, 0])
                linear_extrude(0.6) text(t[1], size = 3.2, font = "Liberation Sans:style=Bold", halign = "center", valign = "center");
        // prise USB de l'ESP32 (face arrière, pour le premier flash)
        translate([0, R_socle - ep - 1, fond_ep + carte_cale + 1.6 + 1.6]) rotate([-90, 0, 0]) linear_extrude(ep + 3)
            hull() for (dx = [-1, 1]) translate([dx*2.75, 0]) circle(d = 7, $fn = 32);
        // trous des vis du fond (avant-trous)
        for (p = vis_fond) translate([p[0], p[1], -1]) cylinder(d = 2.5, h = 30, $fn = 24);
        // passage des pattes du moteur (avant-trous M3)
        for (s = [-1, 1]) translate([mot_xy[0] + s*mot_pattes/2, mot_xy[1], mot_face - 1]) cylinder(d = 2.5, h = 12, $fn = 24);
    }
}

module support_moteur() {
    difference() {
        union() {
            translate([0, 0, mot_face]) linear_extrude(3) difference() {
                translate([-24, entraxe - 6]) square([48, 26]);
                circle(r = 43);
                translate(axe_xy) circle(r = 12.5);
            }
            for (s = [-1, 1]) translate([s*mot_pattes/2 - 3.5, mot_xy[1] - 3.5, mot_face])
                cube([7, 7, H - pont_ep - mot_face + 0.01]);
            for (s = [-1, 1]) translate([s*24 - (s > 0 ? 3 : 0), entraxe - 6, mot_face])
                cube([3, 26, H - pont_ep - mot_face + 0.01]);
        }
    }
}

// Cadre de l'écran : 2 lèvres (haut et bas) qui clipsent la carte
module cadre_ecran() {
    // origine : centre de l'image, sur la face intérieure de la façade ; +Y vers l'intérieur
    pcb_cx = -(tft_aa_c[0] - tft_pcb[0]/2);      // centre carte / centre image en X
    pcb_cz =  (tft_aa_c[1] - tft_pcb[1]/2);      // centre carte / centre image en Z
    prof = tft_vitre + 1.6;
    translate([pcb_cx, 0, pcb_cz]) for (s = [-1, 1]) {
        // mur
        translate([-tft_pcb[0]/2 + 6, 0, s > 0 ? tft_pcb[1]/2 + 0.3 : -tft_pcb[1]/2 - 0.3 - 1.4])
            cube([tft_pcb[0] - 12, prof + 1.2, 1.4]);
        // lèvre
        translate([-tft_pcb[0]/2 + 6, prof + 0.2, s > 0 ? tft_pcb[1]/2 + 0.3 - 0.8 : -tft_pcb[1]/2 - 0.3])
            cube([tft_pcb[0] - 12, 1.0, 0.8]);
    }
    // butées côté droit (broches) : la carte ne glisse pas
    translate([pcb_cx + tft_pcb[0]/2 + 0.3, 0, pcb_cz - 6]) cube([1.4, prof, 12]);
}

// ------------------------------------------------------------
//  PLATEAU – s'imprime à l'envers (dessus sur le plateau de la K2)
// ------------------------------------------------------------
module plateau() {
    difference() {
        union() {
            translate([0, 0, z_plateau]) cylinder(r = R_plateau, h = plateau_ep, $fn = 360);
            translate([0, 0, z_plateau - jupe_h]) difference() {      // jupe qui cache le jeu
                cylinder(r = R_plateau, h = jupe_h + 0.01, $fn = 360);
                translate([0, 0, -1]) cylinder(r = jupe_r_int, h = jupe_h + 2, $fn = 360);
            }
            translate([0, 0, H + 1]) cylinder(d = 30, h = z_plateau - H - 1 + 0.01);   // moyeu
        }
        tore(R_billes, gorge_r, z_bille);
        translate([0, 0, 0]) cylinder(d = vis_d, h = 100, $fn = 32);
        // tête de la vis M8 (hexagone) + logement du bouchon
        translate([0, 0, z_plateau + plateau_ep - bouchon_h - tete_m8_h]) hexagone(tete_m8 + 0.3, tete_m8_h + 0.01);
        translate([0, 0, z_plateau + plateau_ep - bouchon_h]) cylinder(d = bouchon_d + 0.3, h = 5);
        // graduations sur le dessus : tous les 10°, plus longues tous les 30°
        for (a = [0:10:350]) rotate(a) translate([a % 30 == 0 ? R_plateau - 14 : R_plateau - 8, -0.6, z_plateau + plateau_ep - 0.6])
            cube([a % 30 == 0 ? 11 : 5, 1.2, 1]);
        // repère zéro (triangle)
        translate([0, -(R_plateau - 18), z_plateau + plateau_ep - 0.6]) linear_extrude(1)
            polygon([[-3, -3.5], [3, -3.5], [0, 2]]);
        // cercles de centrage
        for (r = [40, 80]) translate([0, 0, z_plateau + plateau_ep - 0.5]) difference() {
            cylinder(r = r + 0.5, h = 1, $fn = 240); translate([0, 0, -1]) cylinder(r = r - 0.5, h = 3, $fn = 240); }
    }
}

module bouchon() {
    difference() {
        cylinder(d = bouchon_d - 0.1, h = bouchon_h);
        translate([0, 0, bouchon_h - 0.5]) for (r = [0, 90]) rotate(r) cube([14, 1.2, 1.2], center = true);
    }
}

// Cage des billes : posée dans l'espace de 3 mm entre pont et plateau
module cage() {
    translate([0, 0, H + 0.5]) difference() {
        cylinder(r = R_billes + cage_larg/2, h = cage_ep, $fn = 240);
        translate([0, 0, -1]) cylinder(r = R_billes - cage_larg/2, h = cage_ep + 2, $fn = 240);
        for (k = [0:nb_billes-1]) rotate(k*360/nb_billes) translate([R_billes, 0, -1]) cylinder(d = bille + 0.5, h = cage_ep + 2, $fn = 48);
    }
}

// ------------------------------------------------------------
//  COURONNE (80 dents) – tourne avec la vis M8 et le plateau
// ------------------------------------------------------------
module couronne() {
    difference() {
        union() {
            translate([0, 0, cour_z0]) linear_extrude(cour_h) engrenage2d(mod, z_couronne, jeu_dents);
            translate([0, 0, cour_z0 + cour_h - 0.01]) cylinder(d = rlt_bague_int, h = 1.01);  // appui sur la bague intérieure du 608
        }
        translate([0, 0, cour_z0 - 1]) cylinder(d = vis_d, h = 20, $fn = 32);
        translate([0, 0, cour_z0 - 0.01]) hexagone(ecrou_m8 + 0.3, 5);                 // écrou Nylstop captif
        for (k = [0:5]) rotate(k*60 + 30) translate([26, 0, cour_z0 - 1]) cylinder(d = 16, h = cour_h + 2);  // allègement
    }
}

module pignon() {
    translate([axe_xy[0], axe_xy[1], cour_z0 + pignon_jeu_bas]) difference() {
        rotate(180/z_pignon) linear_extrude(cour_h - pignon_jeu_bas) engrenage2d(mod, z_pignon, jeu_dents);
        // axe : 1,5 mm rond puis méplats (3 mm sur plats)
        translate([0, 0, -1]) cylinder(d = axe_d + 0.25, h = 1 + axe_rond_h - pignon_jeu_bas, $fn = 32);
        translate([0, 0, -0.01]) linear_extrude(20) intersection() {
            circle(d = axe_d + 0.15, $fn = 32); square([axe_plats + 0.1, 10], center = true); }
    }
}

// ------------------------------------------------------------
//  FOND + logement de l'accu + trappe
// ------------------------------------------------------------
module fond() {
    accu_ext = [accu_l + 6, accu_d + 4];
    difference() {
        union() {
            linear_extrude(fond_ep) offset(-ep - 0.3) contour_socle();
            // tube de l'accu (ouvert dessous, fermé dessus)
            translate([accu_c[0], accu_c[1], fond_ep]) difference() {
                translate([-accu_ext[0]/2, -accu_ext[1]/2, 0]) cube([accu_ext[0], accu_ext[1], accu_d + 2]);
                translate([-accu_l/2, -accu_d/2, -1]) cube([accu_l, accu_d, accu_d + 0.5 + 1]);
                // fentes des contacts (plaque + ressort) aux deux bouts, par le dessus
                for (s = [-1, 1]) translate([s*(accu_l/2 + 0.6) - 0.45, -6.3, 4]) cube([0.9, 12.6, 40]);
                for (s = [-1, 1]) translate([s*(accu_l/2 + 1.5), 0, accu_d/2]) rotate([0, 90, 0]) cylinder(d = 3, h = 4, center = true);  // fil
            }
            // cales et coins des cartes
            intersection() {
            linear_extrude(40) offset(-ep - 0.3) contour_socle();
            for (c = cartes) translate([c[1][0], c[1][1], fond_ep]) difference() {
                translate([-c[2][0]/2 - 1.2, -c[2][1]/2 - 1.2, 0]) cube([c[2][0] + 2.4, c[2][1] + 2.4, carte_cale + 2]);
                translate([-c[2][0]/2 - 0.2, -c[2][1]/2 - 0.2, carte_cale]) cube([c[2][0] + 0.4, c[2][1] + 0.4, 10]);
                translate([-c[2][0]/2 + 2, -c[2][1]/2 + 2, -1]) cube([c[2][0] - 4, c[2][1] - 4, 10]);
                // côtés ouverts pour les fils
                translate([-c[2][0]/2 + 4, -50, carte_cale]) cube([c[2][0] - 8, 100, 10]);
                translate([-50, -c[2][1]/2 + 4, carte_cale]) cube([100, c[2][1] - 8, 10]);
            }}
        }
        // ouverture sous l'accu + feuillure de la trappe
        translate([accu_c[0] - accu_l/2, accu_c[1] - accu_d/2, -1]) cube([accu_l, accu_d, 10]);
        translate([accu_c[0] - accu_l/2 - 4, accu_c[1] - accu_d/2 - 4, -0.01]) cube([accu_l + 8, accu_d + 8, 2.05]);
        for (s = [-1, 1]) translate([accu_c[0] + s*(accu_l/2 + 2), accu_c[1], -1]) cylinder(d = 2.5, h = fond_ep + 1, $fn = 24);
        // vis du fond (fraisées)
        for (p = vis_fond) translate([p[0], p[1], -0.01]) { cylinder(d = 3.4, h = 10, $fn = 24); cylinder(d1 = 6.6, d2 = 3.4, h = 1.6, $fn = 24); }
        // logements des patins (Ø10)
        for (p = [[90, 40], [-90, 40], [70, -70], [-70, -70]]) translate([p[0], p[1], -0.01]) cylinder(d = 10.5, h = 1);
        // nom
        translate([45, -40, -0.01]) mirror([1, 0, 0]) linear_extrude(0.6)
            text("PLATEAU TOURNANT", size = 5, font = "Liberation Sans:style=Bold", halign = "center");
    }
}

module trappe() {
    difference() {
        translate([accu_c[0] - accu_l/2 - 4 + 0.2, accu_c[1] - accu_d/2 - 4 + 0.2, 0]) cube([accu_l + 7.6, accu_d + 7.6, 2]);
        for (s = [-1, 1]) translate([accu_c[0] + s*(accu_l/2 + 2), accu_c[1], -0.01]) {
            cylinder(d = 3.4, h = 3, $fn = 24); cylinder(d1 = 6.6, d2 = 3.4, h = 1.6, $fn = 24); }
        translate([accu_c[0], accu_c[1], -0.01]) linear_extrude(0.6) mirror([1, 0, 0])
            text("18650", size = 6, font = "Liberation Sans:style=Bold", halign = "center", valign = "center");
    }
}

// ------------------------------------------------------------
//  BOUTON du potentiomètre (comme celui de l'alim labo)
// ------------------------------------------------------------
pot_axe_d   = 6.8;   // tige crantée (mesurée)
pot_dents   = 18;    // (*) nombre de dents de la tige
pot_jeu     = -0.15; // serrage (négatif = plus serré)
pot_tige    = 8;     // longueur de la tige crantée (mesurée)
pot_filet   = 6;     // longueur du filetage (mesurée)
bouton_d    = 20;
module bouton(couleur = "corps") {
    loge_d = 12.5;                       // dégagement de l'écrou
    loge_h = pot_filet - ep + 0.5;       // filetage + écrou qui dépassent de la façade
    prof   = pot_tige - 1;
    h      = loge_h + prof + 2.5;
    module trait(e = 0) translate([-0.9 - e, 1.5, h - 1.2]) cube([1.8 + 2*e, bouton_d/2, 1.21 + e]);
    if (couleur == "repere") trait();
    else difference() {
        cylinder(d = bouton_d, h = h);
        for (i = [0:23]) rotate(i*15) translate([bouton_d/2 + 0.3, 0, 2.5]) cylinder(d = 1.6, h = h, $fn = 16);
        translate([0, 0, -0.01]) cylinder(d = loge_d, h = loge_h);
        translate([0, 0, loge_h - 0.01]) linear_extrude(prof) union() {
            r = pot_axe_d/2 - 0.4 + pot_jeu;
            circle(r = r - 0.35);
            for (k = [0:pot_dents-1]) rotate(k*360/pot_dents) translate([r - 0.35, 0]) circle(r = 0.4, $fn = 12);
        }
        trait(0.01);
    }
}

// ------------------------------------------------------------
//  CACHE de la couronne et du pignon (évite que les fils s'y prennent)
//  Se clipse sur 4 nervures sous le pont. À monter APRÈS le plateau + couronne,
//  et AVANT le moteur. S'imprime tel quel (fond sur le plateau de la K2).
// ------------------------------------------------------------
cache_ep     = 1.6;               // parois
cache_r      = 44;                // rayon intérieur autour de la couronne (Ø82)
cache_z_bas  = 28.5;              // dessous du fond du cache (l'écrou descend à 31)
cache_z_haut = H - pont_ep - 0.5; // 0,5 mm sous le pont
cache_nerv   = [0, 180, 210, 330];// nervures où il se clipse
module cache_couronne() {
    zf = cache_z_bas + 1.8;       // dessus du fond
    xb = 24;                      // flancs du support moteur (x = ±21 à ±24)
    difference() {
        union() {
            // fond
            translate([0, 0, cache_z_bas]) cylinder(r = cache_r + cache_ep, h = 1.8, $fn = 180);
            // paroi ronde (ouverte côté moteur)
            translate([0, 0, cache_z_bas]) linear_extrude(cache_z_haut - cache_z_bas) difference() {
                circle(r = cache_r + cache_ep, $fn = 180);
                circle(r = cache_r, $fn = 180);
                translate([-xb, 0]) square([2*xb, 100]);
            }
            // joues le long du support moteur, jusqu'au fond du support
            for (sx = [-1, 1]) translate([sx > 0 ? xb : -xb - cache_ep, sqrt(pow(cache_r, 2) - xb*xb) - 1, cache_z_bas])
                cube([cache_ep, entraxe + 22 + cache_ep - sqrt(pow(cache_r, 2) - xb*xb) + 1, cache_z_haut - cache_z_bas]);
            // paroi du fond, au-dessus de la plaque du support moteur
            translate([-xb - cache_ep, entraxe + 20.2, mot_face + 3.1]) cube([2*xb + 2*cache_ep, cache_ep, cache_z_haut - mot_face - 3.1]);
            // pattes qui se clipsent sur les nervures
            for (a = cache_nerv) rotate(a) translate([cache_r, -4.5, cache_z_haut - 6.5]) cube([18, 9, 6.5]);
        }
        // passage de la vis M8 (qui tourne) et du corps du moteur
        translate([0, 0, cache_z_bas - 1]) cylinder(d = 16, h = 5);
        translate([mot_xy[0], mot_xy[1], cache_z_bas - 1]) cylinder(r = mot_corps_d/2 + 1.5, h = mot_face - cache_z_bas + 1.2);
        // fentes des nervures (2,4 mm + 0,15 de jeu), ouvertes vers le haut
        for (a = cache_nerv) rotate(a) translate([cache_r + 1, -1.275, cache_z_haut - 6.6]) cube([20, 2.55, 8]);
        // petites ouvertures d'aération / de contrôle de la couronne
        for (k = [0:5]) rotate(k*60 - 90 + 30) translate([24, 0, cache_z_bas - 1]) cylinder(d = 8, h = 4);
    }
}

// ------------------------------------------------------------
//  FANTÔMES (pour l'assemblage et la vérification)
// ------------------------------------------------------------
module fantome_moteur() {
    translate([mot_xy[0], mot_xy[1], mot_face - mot_corps_h]) cylinder(d = mot_corps_d, h = mot_corps_h);
    translate([mot_xy[0], mot_xy[1], mot_face - 1]) hull() for (s = [-1, 1]) translate([s*mot_pattes/2, 0]) cylinder(d = 7, h = 1);
    translate([mot_xy[0] - 8.5, mot_xy[1], mot_face - mot_corps_h + 1]) cube([17, 17, 16]);   // boîte des fils (*)
    translate([axe_xy[0], axe_xy[1], mot_face]) cylinder(d = mot_rond_d, h = mot_rond_h);
    translate([axe_xy[0], axe_xy[1], mot_face]) cylinder(d = axe_d, h = mot_rond_h + axe_rond_h + axe_plats_h);
}
module fantome_vis() {
    translate([0, 0, 28]) cylinder(d = 8, h = z_plateau + plateau_ep - bouchon_h - 28);
    translate([0, 0, cour_z0 - (ecrou_m8_h - 5)]) hexagone(ecrou_m8, ecrou_m8_h);
    translate([0, 0, z_plateau + plateau_ep - bouchon_h - tete_m8_h]) hexagone(tete_m8, 5.3);
    translate([0, 0, cour_z0 + cour_h + 1]) difference() { cylinder(d = rlt_d, h = rlt_h); translate([0,0,-1]) cylinder(d = 8, h = 9); }
}
module fantome_billes() for (k = [0:nb_billes-1]) rotate(k*360/nb_billes) translate([R_billes, 0, z_bille]) sphere(d = bille, $fn = 24);
module fantome_cartes() {
    for (c = cartes) translate([c[1][0] - c[2][0]/2, c[1][1] - c[2][1]/2, fond_ep + carte_cale]) cube([c[2][0], c[2][1], c[3]]);
    translate([accu_c[0], accu_c[1], fond_ep + accu_d/2]) rotate([0, 90, 0]) cylinder(d = 18.5, h = 65, center = true);
}
module fantome_facade() {
    // écran
    translate([tft_x - (tft_aa_c[0] - tft_pcb[0]/2) - tft_pcb[0]/2, -Yf + ep, z_cmd + (tft_aa_c[1] - tft_pcb[1]/2) - tft_pcb[1]/2])
        cube([tft_pcb[0], tft_vitre + 1.6, tft_pcb[1]]);
    // potentiomètre (corps 17 x 25 broches comprises)
    translate([pot_x - 8.5, -Yf + ep, z_cmd - 8.5]) cube([17, 25, 17]);
    // interrupteur (*)
    translate([inter_x - 6, -Yf + ep, z_cmd - 9]) cube([12, 20, 18]);
    // TTP223
    translate([ttp_x - ttp_pcb[0]/2, -Yf + ttp_peau, z_cmd - ttp_pcb[1]/2]) cube([ttp_pcb[0], 3, ttp_pcb[1]]);
}

// ------------------------------------------------------------
//  SORTIES
// ------------------------------------------------------------
module a_lenvers(z) translate([0, 0, z]) rotate([180, 0, 0]) children();

if (piece == "assemblage") {
    color("SlateGray") socle();
    color("Gainsboro", 0.9) plateau();
    color("Orange") cage();
    color("SteelBlue") couronne();
    color("Tomato") pignon();
    color("DimGray") fond();
    color("DimGray") trappe();
    color("White") translate([0, 0, z_plateau + plateau_ep - bouchon_h]) bouchon();
    color("Silver") fantome_billes();
    color("Orange", 0.8) cache_couronne();
    color("Gold") fantome_moteur();
    color("Silver") fantome_vis();
    color("Green") fantome_cartes();
    color("RoyalBlue") fantome_facade();
    color("DimGray") translate([pot_x, -Yf, z_cmd]) rotate([90, 0, 0]) bouton();
}
else if (piece == "coupe") intersection() {
    union() { color("SlateGray") socle(); color("Gainsboro") plateau(); color("SteelBlue") couronne(); color("Tomato") pignon();
              color("DimGray") fond(); color("Gold") fantome_moteur(); color("Silver") fantome_vis(); color("Silver") fantome_billes(); color("Orange") cage(); }
    translate([-0.5, -200, -50]) cube([400, 400, 200]);
}
else if (piece == "socle")    a_lenvers(H) socle();
else if (piece == "plateau")  a_lenvers(z_plateau + plateau_ep) plateau();
else if (piece == "cage")     translate([0, 0, -(H + 0.5)]) cage();
else if (piece == "couronne") translate([0, 0, -cour_z0]) couronne();
else if (piece == "pignon")   translate([-axe_xy[0], -axe_xy[1], -(cour_z0 + pignon_jeu_bas)]) pignon();
else if (piece == "fond")     fond();
else if (piece == "trappe")   trappe();
else if (piece == "cache")    translate([0, 0, -cache_z_bas]) cache_couronne();
else if (piece == "cache_pos") cache_couronne();
else if (piece == "bouchon")  bouchon();
else if (piece == "bouton")   bouton("corps");
else if (piece == "bouton_repere") bouton("repere");
// fantômes séparés pour la vérification
else if (piece == "f_moteur") fantome_moteur();
else if (piece == "f_vis")    fantome_vis();
else if (piece == "f_billes") fantome_billes();
else if (piece == "f_cartes") fantome_cartes();
else if (piece == "f_facade") fantome_facade();
else if (piece == "socle_pos")    socle();
else if (piece == "plateau_pos")  plateau();
else if (piece == "cage_pos")     cage();
else if (piece == "couronne_pos") couronne();
else if (piece == "pignon_pos")   pignon();
