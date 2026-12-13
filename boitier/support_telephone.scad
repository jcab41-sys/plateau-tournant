// ============================================================
//  SUPPORT DE TÉLÉPHONE à bras articulé – plateau tournant
//  Téléphone : Honor 8X sans coque (cotes constructeur, à vérifier (*))
//
//  pied lesté  →  maillon(s) amovibles  →  tête  →  pince du téléphone
//  Chaque articulation : vis M5 x 25 + molette (écrou M5 caché dans la joue).
//  Rotation portrait / paysage : vis M5 x 25 + molette entre tête et pince.
//  Ajoute ou enlève des maillons pour allonger / raccourcir le bras.
// ============================================================

piece = "assemblage"; // [assemblage, pied, couvercle_lest, maillon, tete, pince, coulisseau, molette, molette_courte]

$fn = 64;

/* [Téléphone] */
tel_l = 160.4;   // (*) longueur
tel_h = 76.6;    // (*) largeur
tel_e = 7.8;     // (*) épaisseur
jeu_tel = 0.8;

/* [Articulations] */
art_d   = 22;    // diamètre des articulations
joue    = 5;     // épaisseur d'une joue (côté femelle)
male    = 10;    // épaisseur de l'articulation mâle
fente   = 10.3;  // écart entre les 2 joues
m5      = 5.4;   // passage vis M5
ecrou5  = 8.3;   // écrou M5 (8 sur plats + jeu)
tete5   = 8.4;   // tête hexagonale M5 dans la molette
L_mail  = 110;   // entraxe d'un maillon
b_ep    = art_d; // épaisseur des maillons = diamètre des articulations (impression à plat sans support)
larg    = 2*joue + fente;   // 20.3

/* [Pied] */
pied  = [150, 110, 18];
lest  = [126, 86, 13];
marge_couv = 9;    // le couvercle déborde de 9 mm autour du logement : place pour les vis
vis_couv = [for (sx = [-1, 1], sy = [-1, 1]) [sx*(lest[0]/2 + 4.5), sy*(lest[1]/2 + 4.5)]];

module hexa(sp, h) cylinder(d = sp/cos(30), h = h, $fn = 6);

// ---------- articulations (axe le long de X, centré à l'origine) ----------
module art_femelle(ecrou = true) {
    difference() {
        for (s = [-1, 1]) translate([s > 0 ? fente/2 : -fente/2 - joue, 0, 0]) rotate([0, 90, 0]) cylinder(d = art_d, h = joue);
        rotate([0, 90, 0]) cylinder(d = m5, h = 40, center = true);
        if (ecrou) translate([fente/2 + joue - 3.5, 0, 0]) rotate([0, 90, 0]) rotate(30) hexa(ecrou5, 5);
    }
}
module art_male() {
    difference() {
        rotate([0, 90, 0]) cylinder(d = art_d, h = male, center = true);
        rotate([0, 90, 0]) cylinder(d = m5, h = 40, center = true);
    }
}

// ---------- MAILLON : mâle en Y = 0, femelle en Y = L_mail ----------
module maillon() {
    difference() {
        union() {
            art_male();
            translate([0, L_mail, 0]) art_femelle();
            // corps : étroit près du mâle (passe entre les joues), large ensuite
            hull() { translate([-male/2, art_d/2 - 2, -b_ep/2]) cube([male, 1, b_ep]);
                     translate([-male/2, art_d/2 + 6, -b_ep/2]) cube([male, 1, b_ep]); }
            hull() { translate([-male/2, art_d/2 + 6, -b_ep/2]) cube([male, 1, b_ep]);
                     translate([-larg/2, art_d/2 + 18, -b_ep/2]) cube([larg, 1, b_ep]); }
            translate([-larg/2, art_d/2 + 18, -b_ep/2]) cube([larg, L_mail - art_d - 18 + art_d/2 - 2, b_ep]);
        }
        rotate([0, 90, 0]) cylinder(d = m5, h = 40, center = true);
        translate([0, L_mail, 0]) rotate([0, 90, 0]) cylinder(d = m5, h = 40, center = true);
        translate([-fente/2 - 0.01, L_mail - 20, -art_d]) cube([fente + 0.02, 40, 2*art_d]);   // fourche : place du mâle suivant (pliage jusqu'à ~30°)
        translate([fente/2 + joue - 3.5, L_mail, 0]) rotate([0, 90, 0]) rotate(30) hexa(ecrou5, 5);
        // allègement
        translate([0, art_d/2 + 28, -b_ep]) linear_extrude(2*b_ep) hull() { circle(d = 8); translate([0, L_mail - art_d - 50]) circle(d = 8); }
    }
}

// ---------- PIED lesté : articulation femelle sur le dessus ----------
z_art_pied = pied[2] + 16;
module pied() {
    difference() {
        union() {
            translate([-pied[0]/2, -pied[1]/2, 0]) minkowski() { cube([pied[0] - 10, pied[1] - 10, pied[2] - 1] + [0, 0, 0]); translate([5, 5, 0]) cylinder(r = 5, h = 1); }
            for (s = [-1, 1]) hull() {
                translate([s > 0 ? fente/2 : -fente/2 - joue, -18, pied[2] - 0.01]) cube([joue, 36, 1]);
                translate([s > 0 ? fente/2 : -fente/2 - joue, 0, z_art_pied]) rotate([0, 90, 0]) cylinder(d = art_d, h = joue);
            }
        }
        translate([-fente/2, -50, pied[2]]) cube([fente, 100, 60]);
        translate([0, 0, z_art_pied]) rotate([0, 90, 0]) cylinder(d = m5, h = 40, center = true);
        translate([fente/2 + joue - 3.5, 0, z_art_pied]) rotate([0, 90, 0]) rotate(30) hexa(ecrou5, 5);
        // logement du lest (par-dessous) + feuillure du couvercle
        translate([-lest[0]/2, -lest[1]/2, -0.01]) cube(lest);
        for (p = vis_couv) translate([p[0], p[1], -1]) cylinder(d = 2.5, h = 13, $fn = 20);   // avant-trous M3
    }
}
module nervures_lest() {
    // cloisons dans le logement : ponts de 40 mm au plus à l'impression, sans support
    for (x = [-lest[0]/6, lest[0]/6]) translate([x - 1, -lest[1]/2, 0]) cube([2, lest[1], lest[2] + 0.01]);
    translate([-lest[0]/2, -1, 0]) cube([lest[0], 2, lest[2] + 0.01]);
}
module couvercle_lest() {
    difference() {
        // couvercle = toute la surface du pied (le pied repose dessus)
        translate([-pied[0]/2, -pied[1]/2, 0]) minkowski() { cube([pied[0] - 10, pied[1] - 10, 1]); translate([5, 5, 0]) cylinder(r = 5, h = 1); }
        for (p = vis_couv) translate([p[0], p[1], -1]) cylinder(d = 3.4, h = 5, $fn = 20);
        for (p = vis_couv) translate([p[0], p[1], -0.01]) cylinder(d1 = 6.6, d2 = 3.4, h = 1.6, $fn = 20);   // fraisage côté table
    }
}

// ---------- TÊTE : articulation mâle + disque de rotation ----------
disque_d = 46; disque_ep = 6; tete_av = 42;
module tete() {
    difference() {
        union() {
            art_male();
            // tige décalée vers le bas (laisse la place à la molette derrière le disque)
            hull() { translate([-male/2, 0, -art_d/2]) cube([male, 1, 8]);
                     translate([-male/2, -tete_av, -disque_d/2 + 2]) cube([male, 1, 8]); }
            translate([0, -tete_av, 0]) rotate([90, 0, 0]) cylinder(d = disque_d, h = disque_ep);
        }
        rotate([0, 90, 0]) cylinder(d = m5, h = 40, center = true);
        translate([0, -tete_av + 1, 0]) rotate([90, 0, 0]) cylinder(d = m5, h = 20);
    }
}

// ---------- PINCE du téléphone (paysage) ----------
// Repère : téléphone centré, X = longueur, Z = largeur (vers le haut),
// dos (appareil photo) vers -Y, écran vers +Y (côté bras).
// Le téléphone est tenu par ses 2 petits côtés (aucune touche n'y est pressée).
// Au dos, les mors ne montent que sur le bas : l'appareil photo reste dégagé (*).
e_t = tel_e + jeu_tel;            // épaisseur logée
ep_m = 2.4;                       // parois des mors
z_bas = -tel_h/2 - 3;             // dessus du rail (3 mm sous le téléphone)
rail_h = 10; rail_y = [-e_t - ep_m, ep_m];
dos_h = 26;                       // hauteur du mors côté dos (depuis le bas du téléphone)
plaque_z = z_bas - rail_h - 24;   // centre de la rotation (disque Ø46)
module mors_u(sens = -1, dos_haut = false) {
    // sens = -1 : mors côté -X ; +1 : côté +X. Origine = face intérieure du mors.
    x0 = sens < 0 ? -5 : 0;
    difference() {
        union() {
            translate([sens < 0 ? -ep_m - 3 : 0, rail_y[0], z_bas - rail_h]) cube([ep_m + 3, rail_y[1] - rail_y[0], tel_h + 3 + rail_h + 2]);  // fond du U
            translate([sens < 0 ? -0.01 : -4, 0.4, z_bas - rail_h]) cube([4.01, ep_m - 0.4, tel_h + 3 + rail_h + 2]);  // lèvre écran (vitre)
            translate([sens < 0 ? -0.01 : -7, rail_y[0], z_bas - rail_h])                                          // dos
                cube([7.01, ep_m, (dos_haut ? tel_h + 5 : dos_h + 3) + rail_h]);
        }
        // passage des prises (USB, casque) au milieu du petit côté
        translate([sens < 0 ? -ep_m - 4 : -1, rail_y[0] + ep_m, -9]) cube([ep_m + 5, e_t - 0.01, 18]);
    }
}
module pince() {
    difference() {
        union() {
            // rail sous le téléphone
            translate([-tel_l/2 - jeu_tel/2 - ep_m - 3, rail_y[0], z_bas - rail_h]) cube([tel_l + 40, rail_y[1] - rail_y[0], rail_h]);
            translate([-tel_l/2 - jeu_tel/2, 0, 0]) mors_u(-1, true);
            // plaque de rotation sous le rail
            hull() {
                translate([-22, rail_y[0], z_bas - rail_h - 0.01]) cube([44, rail_y[1] - rail_y[0], 1]);
                translate([0, rail_y[1], plaque_z]) rotate([90, 0, 0]) cylinder(d = 46, h = rail_y[1] - rail_y[0]);
            }
        }
        translate([0, 5, plaque_z]) rotate([90, 0, 0]) cylinder(d = m5, h = 30);
        translate([0, rail_y[0] - 0.01, plaque_z]) rotate([-90, 0, 0]) rotate(30) hexa(ecrou5, 4.2);
        for (x = [70:5:100]) translate([x, rail_y[1] - 0.5, z_bas - 3]) cube([0.6, 1, 3]);
    }
}
// mors mobile : glisse sur le rail, bloqué par une molette (côté écran)
module coulisseau() {
    lc = 20;
    difference() {
        union() {
            translate([0, rail_y[0] - 3, z_bas - rail_h - 3]) cube([lc, rail_y[1] - rail_y[0] + 6, rail_h + 6]);
            translate([0, 0, 0]) mors_u(1, false);
            translate([-7, rail_y[0] - 3, z_bas - rail_h - 3]) cube([7 + ep_m + 3, 3.01, dos_h + 3 + rail_h + 3]);
            translate([lc/2 - 1, rail_y[1] + 3 - 0.01, z_bas - rail_h/2]) rotate([-90, 0, 0]) cylinder(d = 14, h = 5);
        }
        translate([-1, rail_y[0] - 0.3, z_bas - rail_h - 0.3]) cube([lc + 2, rail_y[1] - rail_y[0] + 0.6, rail_h + 0.6]);
        translate([lc/2 - 1, rail_y[1], z_bas - rail_h/2]) rotate([-90, 0, 0]) cylinder(d = m5, h = 20);
        translate([lc/2 - 1, rail_y[1] + 4, z_bas - rail_h/2]) rotate([-90, 0, 0]) rotate(30) hexa(ecrou5, 5);
    }
}

// ---------- MOLETTE (tête de vis M5 hexagonale noyée) ----------
module molette(h = 12) {
    difference() {
        cylinder(d = 26, h = h);
        for (i = [0:17]) rotate(i*20) translate([13.6, 0, -1]) cylinder(d = 3.4, h = h + 2, $fn = 16);
        translate([0, 0, -1]) cylinder(d = m5, h = h + 2);
        translate([0, 0, 2.5]) rotate(30) hexa(tete5, h);
    }
}

// ------------------------------------------------------------
//  ASSEMBLAGE (2 maillons) et pièces à imprimer
// ------------------------------------------------------------
if (piece == "assemblage") {
    color("DimGray") { pied(); nervures_lest(); }
    a0 = 55; a1 = -75;
    translate([0, 0, z_art_pied]) rotate([a0, 0, 0]) {
        color("Orange") maillon();
        translate([0, L_mail, 0]) rotate([a1, 0, 0]) {
            color("Orange") maillon();
            translate([0, L_mail, 0]) rotate([-(a0 + a1), 0, 0]) rotate([0, 0, 180]) {
                color("SteelBlue") tete();
                color("SteelBlue") translate([12, -tete_av + 14, 0]) rotate([90, 0, 0]) molette(12);
                translate([0, -tete_av - disque_ep - rail_y[1], -plaque_z]) {
                    color("Gainsboro") pince();
                    color("Gainsboro") translate([tel_l/2 + jeu_tel/2, 0, 0]) coulisseau();
                    color("#222", 0.85) translate([-tel_l/2, -tel_e - jeu_tel/2, -tel_h/2]) cube([tel_l, tel_e, tel_h]);
                }
            }
        }
    }
}
else if (piece == "pied")            union() { pied(); nervures_lest(); }
else if (piece == "couvercle_lest")  couvercle_lest();
else if (piece == "maillon")         maillon();
else if (piece == "tete")            rotate([90, 0, 0]) tete();
else if (piece == "pince")           rotate([90, 0, 0]) pince();
else if (piece == "coulisseau")      rotate([90, 0, 0]) coulisseau();
else if (piece == "molette")         molette(12);
