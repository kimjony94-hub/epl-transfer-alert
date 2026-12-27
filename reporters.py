"""사용자가 정한 기자·매체 등급 (2026-12-27, 맨유 카페 공신력 글 기준). 매체보다 글쓴이가 우선이다.
두 등급에 모두 적힌 기자는 높은 쪽을 쓴다. 원어 이름을 확신할 수 없는 기자는 넣지 않았다."""

TIERS = {
    "1티어": """David Ornstein, Kristof Terreur, Tom Bogert, César Luis Merlo, Mike Verweij, Saber Desfarges, Loïc Tanzi, Julien Maynard, Mohamed Bouhafsi, Fabrice
        Hawkins, Yağız Sabuncuoğlu, Simon Stone, Laurie Whitwell, Howard Nurse, Simon Peach, Stuart Brennan, Jack Gaughan, Simon Bajkowski, Matt Law, Nizaar
        Kinsella, Chris Bascombe, Paul Joyce, Charles Watts, Lyall Thomas, Alasdair Gold, David Hytner, Ashley Preece, Gregg Evans, Jacob Tanswell, John
        Percy, Shamoon Hafez, Liam Keen, Steve Madeley, Tim Spiers, Rob Tanner, Phil Hay, Adam Pope, Graham Smyth, Beren Cross, Andy Naylor, Matt Woosnam,
        Patrick Boyland, Roshane Thomas, Peter Rutzler, Chris Waugh, Keith Downie, George Caulkin, Lee Ryder, Daniel Taylor, Paul Taylor, Ahmed Shooble, Alan
        Nixon, Danny Hall, Sami Mokbel, Georg Holzner, Frank Linkesch, Matthias Dersch, Sebastian Weßling, Raphael Honigstein, Sven Westerschulze, Thomas
        Hiete, Jurek Rohrberg, Elmar Redemann, Dirk große Schlarmann, Marc Behrenbeck, Guido Schäfer, Oliver Hartmann, Antje Henselin-Rudolph, Andreas
        Hunzinger, Matteo Moretto, Alberto Montero, Melchor Ruiz, Mario Torrejón, José Luis Sánchez, Arancha Rodríguez, Juanmi Sánchez, Javi Mata, Fran
        Montes, Nacho Pérez, Candela Vázquez, Alberto Fernández, José Manuel García, Xavi Campos, Fernando Polo, Héctor Gómez, Julio Insa, Fran Guaita, Mateo
        González, Rubén Uría, David Medina, Antonio Ruiz, Antonio Vitiello, Matteo Barzaghi, Fabrizio Biasin, Romeo Agresti, Niccolò Ceccarini, Bruno Salomon,
        Abdellah Boulma, Mathieu Grégoire, Alexandre Jacquin, Marcel van der Kraan, Tim van Duijn, Rik Elfrink, Marco Timmer, Mikos Gouka, Martijn Krabbendam""",
    "1.5티어": """Fabrizio Romano, Gianluca Di Marzio, James Horncastle, Bruno Andrade, Pedro Sepúlveda, Paul Hirst, James Ducker, Simon Johnson, Liam Twomey, James
        Pearce, Melissa Reddy, James McNicholas, Chris Wheatley, Mark Mann-Bryans, Henry Winter, Amy Lawrence, John Cross, Ben Dinnery, Jacob Steinberg, Dan
        Kilpatrick, Jay Harris, Michael Bridge, Jonathan Veal, George Sessions, Charlie Eccleshare, Nancy Froston, Jordan Blackwell, James Sharpe, Rob
        Dorsett, Dan Sheldon, Luke Edwards, Craig Hope, Jacob Whitehead, Phil McNulty, Dan Roan, Pol Ballús, Nathan Gissing, José Félix Díaz, Mario Cortegana,
        Guillermo Rai, Albert Rogé, Josep Capdevila, Moi Llorens, Roger Torelló, Gerard Romero, Toni Juanmartí, Belén Sánchez, Dani Meroño, Nacho Sanchis,
        Carlos Bosch, Beñat Barreto, Mikel Recalde, Kerry Hau, Patrick Berger, Dirk Krampe, Florian Gröger, Kevin Pinnow, Philipp Hinze, Pietro Mazzara,
        Daniele Longo, Luca Marchetti, Daniele Mari, Pietro Lazzerini, Francesco Guerrieri, Filippo Biafora, Angelo Mangiante, Jacopo Aliprandi, Jeroen
        Kapteijns, Valentijn Driessen, Freek Jansen, Lentin Goodijk, Johan Inan, Paul Tenorio, Greg O'Keeffe, Uriel Iugt, Germán García Grova, Eduardo Burgos,
        Arthur Perrot, Santi Aouna""",
    "2티어": """Francesco Porzio, Julien Laurens, Jamie Jackson, Ian Doyle, Neil Jones, Paul Gorst, David Ockop, Dominic King, Simon Hughes, Dean Jones, James Olley,
        Mark Critchley, Adam Crafton, Andy Mitten, Alex Crook, Samuel Luckhurst, Alex Turk, Rob Dawson, Sam Lee, Martin Blackburn, Simon Mullock, Ben Jacobs,
        Simon Phillips, Paul O'Keefe, Tom Collomosse, Dominic Fifield, Nick Purewal, Chris Wheeler, Matt Lawton, Tom Roddy, Rob Harris, Sam Dean, Jason Burt,
        Dermot Corrigan, Mike McGrath, Dharmesh Sheth, Jonathan Shrager, Alfredo Pedullà, Marco Barzaghi, Pasquale Guarro, Luis Rojo, Sique Rodríguez, Javi
        Miguel, Gabriel Sans, Manu Sainz, Santi Ovalle, Joaquim Piera, Helena Condis, Víctor Navarro, Ferran Martínez, Sergio Valentín, Miguel Ángel Díaz,
        Tobi Altschäffl, Florian Plettenberg, Manuel Bonke, Philipp Kessler, Christian Falk, Maximilian Koch, Kike Marín, Kaveh Solhekol, Jeremy Wilson,
        Giovanni Albanese, James Benge, Simon Collings, Marc Schmidt, Sacha Tavolieri, Christian Ortlepp""",
    "3티어": """Guillem Balague, Sam Pilger, Duncan Castles, James Robson, Nicolò Schira, Constantin Eckner, Fredrik Filtvedt, Jan Aage Fjørtoft, David Amoyal, David
        Maddock, David Lynch, Duncan Wright, Matt Hughes, Ian Ladyman, Jim White, Tyrone Marshall, Alexis Bernard, Gianluigi Longari, Miguel Delaney, Adrian
        Kajumba, José Álvarez, Diego Torres""",
}

# 등급이 기자마다 다르지만 매체 자체는 믿을 만하다고 적힌 곳
GOOD = {"BBC", "BBC Sport", "The Athletic", "The New York Times", "Der Spiegel", "Ouest-France", "PA", "PA Media", "Press Association"}

# 이름과 다른 X 계정. 이름과 같은 계정(@AdamCrafton_ 등)은 저절로 알아본다
HANDLES = {"sistoney67": "Simon Stone", "jacobsben": "Ben Jacobs", "alexcrook": "Alex Crook", "bergerpj": "Patrick Berger", "mattemoretto": "Matteo Moretto",
           "glongari": "Gianluigi Longari", "yagosabuncuoglu": "Yağız Sabuncuoğlu", "dimarzio": "Gianluca Di Marzio", "mcgrathmike": "Mike McGrath",
           "plettigoal": "Florian Plettenberg", "santijfm": "Santi Aouna", "mattlawdt": "Matt Law", "telegraphducker": "James Ducker", "hirstclass": "Paul Hirst",
           "robdawsonespn": "Rob Dawson", "tymarshallmen": "Tyrone Marshall", "samimokbelbbc": "Sami Mokbel", "nicoschira": "Nicolò Schira",
           "cfbayern": "Christian Falk", "alfredopedulla": "Alfredo Pedullà", "skykaveh": "Kaveh Solhekol", "skysportssheth": "Dharmesh Sheth",
           "jpercytelegraph": "John Percy", "jacobsteinberg": "Jacob Steinberg", "honigstein": "Raphael Honigstein", "jamespearcelfc": "James Pearce",
           "chriswheelerdm": "Chris Wheeler", "robdorsettsky": "Rob Dorsett"}
