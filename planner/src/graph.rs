use crate::data::load;
use anyhow::{Result, ensure};
use petgraph::graph::{DiGraph, NodeIndex};
use petgraph::visit::EdgeRef;
use serde::{Deserialize, Serialize};
use std::{
    collections::{HashMap, HashSet, VecDeque},
    path::Path,
};

#[derive(Serialize, Deserialize)]
pub struct Link {
    pub source: String,
    pub relation: String,
    pub target: String,
}
pub fn relationships(root: &Path) -> Result<Vec<Link>> {
    let mut links = Vec::new();
    let mut edge = |s: &str, relation: &str, t: &str| {
        links.push(Link {
            source: s.into(),
            relation: relation.into(),
            target: t.into(),
        })
    };
    for row in load::<HashMap<String, String>>(root, "resources")? {
        edge(&row["resource"], "process", &row["local_processing"]);
        edge(&row["local_processing"], "serves", &row["domestic_use"]);
        edge(
            &row["resource"],
            "candidate input",
            &row["existing_export_parent"],
        );
        edge(&row["resource"], "verify", &row["proof_required"]);
    }
    for r in load::<HashMap<String, String>>(root, "products")? {
        edge(&r["resource_to_test"], "candidate input", &r["product"]);
        edge(&r["product"], "requires skill", &r["qualification"]);
        edge(&r["product"], "check imports", &r["external_requirement"]);
        edge(&r["product"], "sector", &r["industry"]);
    }
    for r in load::<HashMap<String, String>>(root, "sectors")? {
        edge(&r["industry"], "uses network", &r["network"]);
        edge(&r["industry"], "possible buyer", &r["buyer"]);
    }
    for r in load::<HashMap<String, String>>(root, "corridors")? {
        edge(&r["via"], "carries", &r["book"]);
    }
    for table in ["workshops", "ventures"] {
        for r in load::<HashMap<String, String>>(root, table)? {
            let name = &r["offer"];
            if table == "workshops" {
                edge(&r["book"], "processing option", name);
            } else {
                edge(&r["source"], "enables", name);
                edge(name, "possible buyer", &r["buyer"]);
            }
            edge(name, "sector", &r["industry"]);
        }
    }
    let mut seen = HashSet::new();
    links.retain(|l| {
        !l.source.is_empty()
            && !l.target.is_empty()
            && seen.insert((l.source.clone(), l.relation.clone(), l.target.clone()))
    });
    Ok(links)
}

pub struct Network {
    graph: DiGraph<String, String>,
    nodes: HashMap<String, NodeIndex>,
    pub names: Vec<String>,
}
impl Network {
    pub fn open(root: &Path) -> Result<Self> {
        let mut graph = DiGraph::new();
        let mut nodes = HashMap::new();
        for link in load::<Link>(root, "relationships")? {
            let mut index =
                |s: String| *nodes.entry(s.clone()).or_insert_with(|| graph.add_node(s));
            let a = index(link.source);
            let b = index(link.target);
            graph.add_edge(a, b, link.relation);
        }
        let mut names: Vec<_> = nodes.keys().cloned().collect();
        names.sort();
        ensure!(!names.is_empty(), "empty capability graph");
        Ok(Self {
            graph,
            nodes,
            names,
        })
    }
    pub fn trace(&self, start: &str, depth: usize) -> Vec<(usize, Link)> {
        let Some(&first) = self.nodes.get(start) else {
            return vec![];
        };
        let mut seen = HashSet::from([first]);
        let mut queue = VecDeque::from([(first, 0)]);
        let mut result = Vec::new();
        while let Some((i, d)) = queue.pop_front() {
            if d >= depth {
                continue;
            }
            for edge in self.graph.edges(i) {
                let j = edge.target();
                result.push((
                    d,
                    Link {
                        source: self.graph[i].clone(),
                        relation: edge.weight().clone(),
                        target: self.graph[j].clone(),
                    },
                ));
                if seen.insert(j) {
                    queue.push_back((j, d + 1));
                }
            }
        }
        result
    }
}
